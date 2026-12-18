"""Lesson 11: the lesson 07 agent as a small web service you can run for real.

`Service.handle()` is the whole service, as one plain function:
request in, (status, JSON body) out. server.py only moves bytes between the
network and this function, so everything here is tested without a socket.

  GET  /healthz   liveness: the process answers (no model call, no money)
  GET  /readyz    readiness: config is valid and today's budget is not spent
  GET  /metrics   the numbers from monitor.py, and the alerts that fire
  POST /ask       {"question": "..."} -> {"answer", "sources", "stop", "request_id"}

Guards, in the order a request meets them:
  1. size and shape   a JSON body, a question of 1..MAX_QUESTION characters
  2. rate limit       a token bucket per client: RATE_PER_MINUTE questions
  3. daily budget     once today's cost reaches DAILY_BUDGET_USD, /ask says
                      "come back later" (503) until midnight UTC
  4. the agent call   with a timeout and the SDK's own retries; each kind of
                      failure has its own status code, never a stack trace

Every request becomes ONE JSON log line, with no question text in it.
"""

from __future__ import annotations

import json
import sys
import tempfile
import time
import uuid
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent.parent / "07"))
from config import Config  # noqa: E402
from monitor import check_alerts, summarize  # noqa: E402

# US dollars per million tokens, December 2026 (input, output). Check the pricing page.
PRICES = {"claude-opus-5-5": (4.00, 20.00), "claude-sonnet-5-5": (2.00, 10.00), "claude-haiku-5-5": (0.10, 0.50)}

MESSAGES = {
    "bad_json": "أرسل JSON فيه الحقل question.",
    "bad_question": "السؤال يجب أن يكون نصاً من حرف واحد إلى {max} حرف.",
    "rate_limited": "أسئلة كثيرة في وقت قصير. انتظر دقيقة ثم أعد المحاولة.",
    "budget": "الخدمة متوقفة مؤقتاً حتى الغد: وصلت ميزانية اليوم إلى حدها.",
    "upstream_busy": "الخدمة مزدحمة الآن. أعد المحاولة بعد قليل.",
    "upstream_timeout": "استغرق الجواب وقتاً أطول من المسموح. أعد المحاولة.",
    "upstream_down": "تعذّر الوصول إلى خدمة الذكاء الاصطناعي. أعد المحاولة بعد قليل.",
    "internal": "حدث خطأ غير متوقع. أرسل رقم الطلب إلى فريق الدعم.",
    "not_found": "لا يوجد مسار بهذا الاسم.",
}


class TokenBucket:
    """`rate` tokens per minute per client, at most `rate` saved up. One question costs one token."""

    def __init__(self, rate: int, clock: Callable[[], float]):
        self.rate, self.clock = rate, clock
        self.buckets: dict[str, tuple[float, float]] = {}   # client -> (tokens, last time)

    def allow(self, client_id: str) -> bool:
        now = self.clock()
        tokens, last = self.buckets.get(client_id, (float(self.rate), now))
        tokens = min(float(self.rate), tokens + (now - last) * self.rate / 60.0)
        allowed = tokens >= 1.0
        self.buckets[client_id] = (tokens - 1.0 if allowed else tokens, now)
        return allowed


class Meter:
    def __init__(self, client, model: str):
        self._client, self.model, self.messages = client, model, self
        self.input_tokens = self.output_tokens = 0

    def create(self, **kwargs):
        response = self._client.messages.create(**kwargs)
        usage = getattr(response, "usage", None)
        self.input_tokens += int(getattr(usage, "input_tokens", 0) or 0)
        self.output_tokens += int(getattr(usage, "output_tokens", 0) or 0)
        return response

    @property
    def usd(self) -> float:
        price_in, price_out = PRICES.get(self.model, (0.0, 0.0))
        return (self.input_tokens * price_in + self.output_tokens * price_out) / 1_000_000


def lesson07_agent(client, question: str, config: Config):
    """The lesson 07 agent, unchanged: memory writes are always refused in the service."""
    from memory import MemoryStore
    from rag_agent import Library, run_agent

    with tempfile.TemporaryDirectory() as tmp:
        library = Library(MemoryStore(Path(tmp) / "memory.json"))
        return run_agent(client, library, question, lambda name, args: False, model=config.model)


def classify_error(error: Exception) -> tuple[int, str]:
    """Map a failure to (HTTP status, message key). Most specific class first."""
    try:
        import anthropic
    except ImportError:   # pragma: no cover - the SDK is in requirements.txt
        return 500, "internal"
    if isinstance(error, anthropic.RateLimitError):
        return 503, "upstream_busy"          # our account is rate limited: ask the member to retry
    if isinstance(error, anthropic.APITimeoutError):   # a subclass of APIConnectionError: check it first
        return 504, "upstream_timeout"
    if isinstance(error, anthropic.APIConnectionError):
        return 502, "upstream_down"
    if isinstance(error, anthropic.APIStatusError) and error.status_code >= 500:
        return 502, "upstream_down"
    return 500, "internal"                  # a 400 from the API is OUR bug: treat it as internal


@dataclass
class Service:
    config: Config
    client: object
    agent: Callable = lesson07_agent
    clock: Callable[[], float] = time.monotonic
    today: Callable[[], str] = lambda: datetime.now(timezone.utc).date().isoformat()
    log: Callable[[dict], None] = lambda line: print(json.dumps(line, ensure_ascii=False), flush=True)
    recent: deque = field(default_factory=lambda: deque(maxlen=2000))
    spent: dict = field(default_factory=dict)          # day -> dollars

    def __post_init__(self):
        self.limiter = TokenBucket(self.config.rate_per_minute, self.clock)

    def budget_left(self) -> float:
        return self.config.daily_budget_usd - self.spent.get(self.today(), 0.0)

    def handle(self, method: str, path: str, body: bytes = b"", client_id: str = "-") -> tuple[int, dict]:
        started = self.clock()
        request_id = uuid.uuid4().hex[:12]
        line = {"time": datetime.now(timezone.utc).isoformat(timespec="seconds"), "request_id": request_id,
                "route": path, "method": method}
        status, payload = self._route(method, path, body, client_id, line)
        line.update(status=status, latency_ms=round((self.clock() - started) * 1000))
        if path == "/ask":
            self.recent.append(line)
        self.log(line)
        payload.setdefault("request_id", request_id)
        return status, payload

    def _route(self, method, path, body, client_id, line) -> tuple[int, dict]:
        if method == "GET" and path == "/healthz":
            return 200, {"status": "alive"}
        if method == "GET" and path == "/readyz":
            ready = self.config.key_set and self.budget_left() > 0
            return (200 if ready else 503), {"ready": ready, "budget_left_usd": round(self.budget_left(), 4),
                                             "config": self.config.describe()}
        if method == "GET" and path == "/metrics":
            summary = summarize(list(self.recent))
            summary["cost_today_usd"] = round(self.spent.get(self.today(), 0.0), 6)
            return 200, {"summary": summary, "alerts": check_alerts(summary, self.config.daily_budget_usd)}
        if method == "POST" and path == "/ask":
            return self._ask(body, client_id, line)
        return 404, {"error": MESSAGES["not_found"]}

    def _ask(self, body: bytes, client_id: str, line: dict) -> tuple[int, dict]:
        try:
            question = json.loads(body.decode("utf-8")).get("question")
        except (UnicodeDecodeError, json.JSONDecodeError, AttributeError):
            line["reason"] = "bad_json"
            return 400, {"error": MESSAGES["bad_json"]}
        if not isinstance(question, str) or not 1 <= len(question.strip()) <= self.config.max_question:
            line["reason"] = "bad_question"
            return 400, {"error": MESSAGES["bad_question"].format(max=self.config.max_question)}
        line["question_chars"] = len(question)          # its length, never its text
        if not self.limiter.allow(client_id):
            line["reason"] = "rate_limited"
            return 429, {"error": MESSAGES["rate_limited"]}
        if self.budget_left() <= 0:
            line["reason"] = "budget"
            return 503, {"error": MESSAGES["budget"]}

        meter = Meter(self.client, self.config.model)
        try:
            result = self.agent(meter, question, self.config)
        except Exception as error:  # noqa: BLE001: every failure gets a status code and a log line
            status, key = classify_error(error)
            line["error"] = type(error).__name__
            return status, {"error": MESSAGES[key]}
        finally:
            day = self.today()
            self.spent[day] = self.spent.get(day, 0.0) + meter.usd
            line.update(cost_usd=round(meter.usd, 6), tokens_in=meter.input_tokens, tokens_out=meter.output_tokens)
        line["stop"] = result.stop
        return 200, {"answer": result.text, "sources": result.sources, "stop": result.stop}

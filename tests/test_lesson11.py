import json
import threading
import urllib.request
from types import SimpleNamespace

import anthropic
import httpx2
import pytest
from conftest import load
from fakes import FakeClient, response, text, usage

config_mod = load("lessons/11/config.py")
monitor = load("lessons/11/monitor.py")
service = load("lessons/11/service.py")
server = load("lessons/11/server.py")

ENV = {"ANTHROPIC_API_KEY": "test-key", "DAILY_BUDGET_USD": "1", "RATE_PER_MINUTE": "2"}
REQ = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def answer_agent(client, question, config):
    client.messages.create(model=config.model, messages=[])      # one metered call
    return SimpleNamespace(text=f"جواب: {question}", sources=["events.md#2"], stop="done")


def make(agent=answer_agent, env=ENV, replies=None):
    logged = []
    clock = Clock()
    client = FakeClient(replies or [response(text("x"), tokens=usage(10_000, 1_000)) for _ in range(20)])
    svc = service.Service(config_mod.load_config(env), client, agent=agent, clock=clock, log=logged.append)
    return svc, clock, logged


def ask(svc, question="متى يغلق الهاكاثون؟", client_id="a"):
    return svc.handle("POST", "/ask", json.dumps({"question": question}).encode("utf-8"), client_id)


# ---- configuration ------------------------------------------------------------------

def test_bad_configuration_stops_the_start_with_every_problem_named():
    with pytest.raises(config_mod.ConfigError) as caught:
        config_mod.load_config({"AGENT_MODEL": "claude-opus-55", "PORT": "eighty", "DAILY_BUDGET_USD": "-1"})
    text_ = " ".join(caught.value.problems)
    assert "AGENT_MODEL" in text_ and "PORT" in text_ and "DAILY_BUDGET_USD" in text_ and "ANTHROPIC_API_KEY" in text_


def test_the_key_is_never_described():
    described = json.dumps(config_mod.load_config(ENV).describe())
    assert "test-key" not in described and '"api_key": "set"' in described


# ---- routes ----------------------------------------------------------------------------

def test_health_ready_metrics_and_unknown_route():
    svc, _, _ = make()
    assert svc.handle("GET", "/healthz")[0] == 200
    status, body = svc.handle("GET", "/readyz")
    assert status == 200 and body["ready"] and body["config"]["api_key"] == "set"
    assert svc.handle("GET", "/metrics")[0] == 200
    assert svc.handle("GET", "/admin")[0] == 404


def test_ask_answers_and_logs_one_line_without_the_question():
    svc, _, logged = make()
    status, body = ask(svc, "سؤال سري جداً")
    assert status == 200 and body["sources"] == ["events.md#2"] and len(body["request_id"]) == 12
    assert len(logged) == 1 and "سؤال سري" not in json.dumps(logged[0], ensure_ascii=False)
    assert logged[0]["question_chars"] == len("سؤال سري جداً")
    assert logged[0]["cost_usd"] == pytest.approx((10_000 * 4 + 1_000 * 20) / 1_000_000)


@pytest.mark.parametrize("body, reason", [
    (b"not json", "bad_json"),
    (json.dumps({"question": ""}).encode(), "bad_question"),
    (json.dumps({"question": "x" * 501}).encode(), "bad_question"),
    (json.dumps({"q": "x"}).encode(), "bad_question"),
    (json.dumps(["x"]).encode(), "bad_json"),
])
def test_bad_requests_are_400_and_cost_nothing(body, reason):
    svc, _, logged = make()
    assert svc.handle("POST", "/ask", body, "a")[0] == 400
    assert logged[0]["reason"] == reason and svc.client.requests == []


def test_rate_limit_is_per_client_and_refills():
    svc, clock, _ = make()
    assert [ask(svc)[0] for _ in range(3)] == [200, 200, 429]
    assert ask(svc, client_id="b")[0] == 200           # another member is not punished
    clock.now += 30                                     # half a minute: one token back at 2/min
    assert ask(svc)[0] == 200 and ask(svc)[0] == 429


def test_daily_budget_closes_ask_and_readiness_until_tomorrow():
    svc, clock, _ = make(env={**ENV, "DAILY_BUDGET_USD": "0.1", "RATE_PER_MINUTE": "100"})
    statuses = [ask(svc)[0] for _ in range(3)]
    assert statuses == [200, 200, 503]                  # each answer costs $0.06
    assert svc.handle("GET", "/readyz")[0] == 503
    svc.today = lambda: "2099-01-01"
    assert ask(svc)[0] == 200


@pytest.mark.parametrize("error, status", [
    (anthropic.RateLimitError("slow", response=httpx2.Response(429, request=REQ), body=None), 503),
    (anthropic.APITimeoutError(request=REQ), 504),
    (anthropic.APIConnectionError(request=REQ), 502),
    (anthropic.InternalServerError("boom", response=httpx2.Response(500, request=REQ), body=None), 502),
    (anthropic.BadRequestError("bad", response=httpx2.Response(400, request=REQ), body=None), 500),
    (KeyError("bug"), 500),
])
def test_each_failure_has_its_own_status_and_no_trace(error, status):
    def failing(client, question, config):
        raise error
    svc, _, logged = make(agent=failing)
    got, body = ask(svc)
    assert got == status and "Traceback" not in json.dumps(body) and body["request_id"]
    assert logged[0]["error"] == type(error).__name__


def test_metrics_turn_into_alerts():
    svc, _, _ = make(env={**ENV, "RATE_PER_MINUTE": "100", "DAILY_BUDGET_USD": "0.5"})
    for _ in range(8):
        ask(svc)
    body = svc.handle("GET", "/metrics")[1]
    assert body["summary"]["requests"] == 8 and body["summary"]["ok"] == 8
    assert any(a.startswith("budget") for a in body["alerts"])


# ---- monitor -------------------------------------------------------------------------

def test_percentile_is_nearest_rank():
    values = list(range(1, 101))
    assert monitor.percentile(values, 50) == 50 and monitor.percentile(values, 95) == 95
    assert monitor.percentile([7], 95) == 7 and monitor.percentile([], 50) is None


def test_sample_log_report():
    events = monitor.read_log(monitor.Path(monitor.__file__).parent / "sample_log.jsonl")
    summary = monitor.summarize(events)
    assert summary["requests"] == 64 and summary["ok"] == 58
    assert summary["errors"] == {"APIConnectionError": 2} and summary["stops"] == {"truncated": 1}
    assert monitor.check_alerts(summary, 5.0) == []
    assert monitor.check_alerts(summary, 0.5)[0].startswith("budget")


def test_few_requests_never_fire_rate_alerts():
    events = [{"route": "/ask", "status": 502, "error": "APIConnectionError"}]
    assert monitor.check_alerts(monitor.summarize(events), 5.0) == []


# ---- the real HTTP layer, on a free local port -----------------------------------------

def test_server_round_trip_and_body_limit():
    svc, _, _ = make()
    httpd = server.ThreadingHTTPServer(("127.0.0.1", 0), server.make_handler(svc))
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{httpd.server_address[1]}"
    try:
        with urllib.request.urlopen(base + "/healthz", timeout=5) as reply:
            assert json.loads(reply.read())["status"] == "alive"
        data = json.dumps({"question": "متى؟"}).encode()
        request = urllib.request.Request(base + "/ask", data=data, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=5) as reply:
            assert json.loads(reply.read().decode("utf-8"))["answer"] == "جواب: متى؟"
        big = urllib.request.Request(base + "/ask", data=b"x" * (server.MAX_BODY + 1))
        with pytest.raises(urllib.error.HTTPError) as caught:
            urllib.request.urlopen(big, timeout=5)
        assert caught.value.code == 413
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_the_real_lesson07_agent_runs_inside_the_service():
    client = FakeClient([response(text("يُغلق التسجيل قبل الهاكاثون بأسبوع."), tokens=usage(3000, 100))])
    svc = service.Service(config_mod.load_config(ENV), client, clock=Clock(), log=lambda line: None)
    status, body = ask(svc)
    assert status == 200 and body["stop"] == "done" and "بأسبوع" in body["answer"]
    sent = client.requests[0]
    assert sent["model"] == "claude-opus-5-5" and {t["name"] for t in sent["tools"]} == {"search_knowledge", "remember"}

"""Lesson 11: from log lines to numbers, and from numbers to alerts.

The service writes one JSON line per request (see service.py). This file
turns those lines into the few numbers that matter:

  requests, error rate        is it working?
  p50 / p95 latency           is it fast enough for most people, and for the slowest?
  cost today vs budget        is it affordable?
  stops: truncated, refused   is the model itself struggling?

and checks them against alert rules. An alert must be rare and mean
something: a rule fires only above a minimum number of requests, so one
failed request at 3 a.m. is not "a 100% error rate".

Run:
    python lessons/11/monitor.py lessons/11/sample_log.jsonl      # offline: the report for a sample day
"""

from __future__ import annotations

import json
import math
import sys
from collections import Counter
from pathlib import Path

ALERTS = {
    "error_rate": 0.05,        # more than 5% of requests failed (5xx)
    "p95_ms": 20_000,          # the slowest 5% waited more than 20 s
    "budget_share": 0.80,      # 80% of the daily budget is spent
    "min_requests": 20,        # below this, rates are noise: say nothing
}


def percentile(values: list[float], p: float) -> float | None:
    """Nearest-rank percentile: the smallest value with at least p% of values at or below it."""
    if not values:
        return None
    ordered = sorted(values)
    rank = max(1, math.ceil(p / 100 * len(ordered)))
    return ordered[rank - 1]


def summarize(events: list[dict]) -> dict:
    asks = [e for e in events if e.get("route") == "/ask"]
    server_errors = [e for e in asks if e.get("status", 0) >= 500]
    latencies = [e["latency_ms"] for e in asks if e.get("status") == 200 and "latency_ms" in e]
    return {
        "requests": len(asks),
        "ok": sum(1 for e in asks if e.get("status") == 200),
        "rejected": dict(Counter(e.get("reason", "?") for e in asks if 400 <= e.get("status", 0) < 500)),
        "errors": dict(Counter(e.get("error", "?") for e in server_errors)),
        "error_rate": round(len(server_errors) / len(asks), 4) if asks else 0.0,
        "p50_ms": percentile(latencies, 50),
        "p95_ms": percentile(latencies, 95),
        "stops": dict(Counter(e["stop"] for e in asks if e.get("stop") and e["stop"] != "done")),
        "cost_usd": round(sum(e.get("cost_usd", 0.0) for e in asks), 6),
    }


def check_alerts(summary: dict, daily_budget_usd: float, rules: dict = ALERTS) -> list[str]:
    alerts = []
    if summary["cost_usd"] >= rules["budget_share"] * daily_budget_usd:
        alerts.append(f"budget: ${summary['cost_usd']:.2f} of ${daily_budget_usd:.2f} spent today")
    if summary["requests"] < rules["min_requests"]:
        return alerts   # too few requests to judge rates and percentiles
    if summary["error_rate"] > rules["error_rate"]:
        alerts.append(f"errors: {summary['error_rate']:.0%} of requests failed {summary['errors']}")
    if summary["p95_ms"] is not None and summary["p95_ms"] > rules["p95_ms"]:
        alerts.append(f"latency: p95 is {summary['p95_ms'] / 1000:.1f} s")
    return alerts


def read_log(path: Path) -> list[dict]:
    events = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                events.append(json.loads(line))
            except json.JSONDecodeError:
                continue   # a half-written last line must not break the report
    return events


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print("usage: python lessons/11/monitor.py <log.jsonl> [daily budget, default 5]")
        return 2
    budget = float(argv[2]) if len(argv) >= 3 else 5.0
    summary = summarize(read_log(Path(argv[1])))
    for key, value in summary.items():
        print(f"{key:<11} {value}")
    alerts = check_alerts(summary, budget)
    print("\n" + ("\n".join(f"ALERT {a}" for a in alerts) if alerts else "no alerts"))
    return 1 if alerts else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main(sys.argv))

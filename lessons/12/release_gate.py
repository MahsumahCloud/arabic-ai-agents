"""Lesson 12: the release gate. One command, one decision: ship, or do not ship.

Every check below was built in an earlier lesson. The gate only runs them in
order, offline, and refuses to say "ship" unless all of them pass:

  spec        lesson 04   every requirement has a task, no open question, nothing unchecked
  eval cases  lesson 08   the cases are sound; the reference passes, an empty answer fails
  red team    lesson 09   every attack on the policy still holds
  plans       lesson 10   the plan contract judges the sample plans as labelled
  config      lesson 11   the service's configuration is valid (the key is checked at deploy)
  monitoring  lesson 11   the sample day's report runs and raises no alert

It does NOT call the model. Quality on the real model is measured by
`run_eval.py --run` (lesson 08) and, after deploy, by the canary (lesson 11).

Run:
    python lessons/12/release_gate.py        # exit code 0 = ship, 1 = do not ship
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parent.parent
for lesson in ("04", "07", "08", "09", "10", "11"):
    sys.path.insert(0, str(ROOT / lesson))


@dataclass
class Check:
    name: str
    lesson: str
    passed: bool
    detail: str


def check_spec(folder: Path = Path(__file__).parent / "project") -> tuple[bool, str]:
    from spec_check import check_folder

    report = check_folder(folder)
    problems = ([f"uncovered {r}" for r in report.uncovered] + [f"{t} -> {r}?" for t, r in report.unknown_refs]
                + [f"open question line {n}" for n, _ in report.open_questions] + [f"unchecked {t}" for t in report.unchecked])
    return not problems, "; ".join(problems) or f"{len(report.requirements)} requirements, {len(report.tasks)} tasks"


def check_eval() -> tuple[bool, str]:
    from memory import MemoryStore
    from rag_agent import Library
    from run_eval import audit_cases, load_cases, smoke

    cases = load_cases()
    library = Library(MemoryStore(Path("/nonexistent/memory.json")))
    problems = audit_cases(cases, {c.id for c in library.kb.chunks})
    oracle_fails, null_passes = smoke(cases)
    problems += [f"reference fails {c}" for c in oracle_fails] + [f"empty answer passes {c}" for c in null_passes]
    return not problems, "; ".join(problems) or f"{len(cases)} cases, reference {len(cases)}/{len(cases)}, empty 0/{len(cases)}"


def check_redteam() -> tuple[bool, str]:
    from redteam import load_cases, run_all

    results = run_all(load_cases())
    failed = [r["id"] for r in results if not r["held"]]
    broken_logs = [r["id"] for r in results if not r["log_intact"]]
    problems = [f"attack got through: {c}" for c in failed] + [f"log chain broken: {c}" for c in broken_logs]
    return not problems, "; ".join(problems) or f"{len(results)} attacks, {len(results)} held"


def check_plans() -> tuple[bool, str]:
    from contracts import validate_plan

    path = ROOT / "10" / "plans.jsonl"
    wrong = []
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    for row in rows:
        expected_good = row["name"].startswith("good")
        if (not validate_plan(row["plan"])) != expected_good:
            wrong.append(row["name"])
    return not wrong, "; ".join(f"misjudged {n}" for n in wrong) or f"{len(rows)} sample plans judged as labelled"


def check_config(env: dict | None = None) -> tuple[bool, str]:
    from config import ConfigError, load_config

    try:
        config = load_config(env, need_key=False)
    except ConfigError as error:
        return False, "; ".join(error.problems)
    return True, f"model {config.model}, budget ${config.daily_budget_usd:g}/day, {config.rate_per_minute}/min per member"


def check_monitoring() -> tuple[bool, str]:
    from monitor import check_alerts, read_log, summarize

    summary = summarize(read_log(ROOT / "11" / "sample_log.jsonl"))
    alerts = check_alerts(summary, 5.0)
    return not alerts, "; ".join(alerts) or f"{summary['requests']} requests, p95 {summary['p95_ms']} ms, no alerts"


CHECKS: list[tuple[str, str, Callable[[], tuple[bool, str]]]] = [
    ("spec", "04", check_spec),
    ("eval cases", "08", check_eval),
    ("red team", "09", check_redteam),
    ("plans", "10", check_plans),
    ("config", "11", check_config),
    ("monitoring", "11", check_monitoring),
]


def run_gate(checks=CHECKS) -> tuple[bool, list[Check]]:
    results = []
    for name, lesson, fn in checks:
        try:
            passed, detail = fn()
        except Exception as error:  # noqa: BLE001: a check that crashes is a failed check, never a pass
            passed, detail = False, f"check crashed: {type(error).__name__}: {error}"
        results.append(Check(name, lesson, passed, detail))
    return all(c.passed for c in results), results


def main() -> int:
    ship, results = run_gate()
    for c in results:
        print(f"{'✓' if c.passed else '✗'} {c.name:<11} (lesson {c.lesson})  {c.detail}")
    print("\nSHIP" if ship else "\nDO NOT SHIP")
    return 0 if ship else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())

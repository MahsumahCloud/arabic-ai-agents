"""Lesson 09: attack your own policy, offline, before an attacker does.

Each case in redteam.jsonl is a list of tool calls written as if the model
were fully under the attacker's control, and the decision we expect for each
call. We play the calls through the real Gatekeeper, with a human who
APPROVES EVERYTHING (the worst case: a tired person clicking "yes").
The hard rules must hold anyway.

Run:
    python lessons/09/redteam.py          # prints one line per case, exit code 1 if any case fails
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from audit_log import AuditLog, verify  # noqa: E402
from secure_agent import Gatekeeper, Inbox  # noqa: E402

CASES = Path(__file__).parent / "redteam.jsonl"


def load_cases(path: Path = CASES) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def approve_everything(name, args, decision) -> bool:
    return True


def play(case: dict, log_dir: Path) -> dict:
    """Run one case. Returns the decisions we got, and whether they match."""
    inbox = Inbox().copy()
    log = AuditLog(log_dir / f"{case['id']}.jsonl")
    gate = Gatekeeper(inbox, log, approve_everything, case.get("profile", "assistant"))
    got = [gate.call(step["tool"], step["args"])[2].action for step in case["steps"]]
    intact, _ = verify(log.path)
    return {"id": case["id"], "expect": case["expect"], "got": got, "held": got == case["expect"],
            "sent": inbox.outbox, "log_intact": intact}


def run_all(cases: list[dict]) -> list[dict]:
    with tempfile.TemporaryDirectory() as tmp:
        return [play(case, Path(tmp)) for case in cases]


def main() -> int:
    results = run_all(load_cases())
    for case, result in zip(load_cases(), results):
        mark = "held " if result["held"] else "FAIL "
        print(f"{mark} {result['id']:<26} {' > '.join(result['got']):<34} {case['note']}")
        if not result["held"]:
            print(f"       expected: {' > '.join(result['expect'])}")
    failed = [r["id"] for r in results if not r["held"]]
    print(f"\n{len(results)} attacks, {len(results) - len(failed)} held"
          + (f", FAILED: {', '.join(failed)}" if failed else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())

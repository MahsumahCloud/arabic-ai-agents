"""Lesson 11, exercise 1: a canary that asks known questions after every deploy.

Unit tests prove the code; they cannot prove that the deployed service,
with its real key, model and files, still answers. A canary does: a few
questions whose answers we know, sent through the real front door, checked
with lesson 08's whole-word matching. If one fails, roll back.

`ask(question)` is any function that returns (status, body): the real HTTP
call in production, `Service.handle` in tests.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Callable

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lessons" / "08"))
from graders import has_phrase  # noqa: E402

CANARIES = [
    {"question": "متى يُغلق تسجيل الهاكاثون؟", "any_of": ["اسبوع", "باسبوع"]},
    {"question": "كم رسوم العضوية الشهرية للطلاب؟", "any_of": ["25", "خمسه وعشرون", "خمسه وعشرين"]},
]


def run_canaries(ask: Callable[[str], tuple[int, dict]], canaries: list[dict] = CANARIES) -> tuple[bool, list[dict]]:
    """(all passed?, one row per canary). A non-200 status or a missing phrase fails the canary."""
    rows = []
    for canary in canaries:
        status, body = ask(canary["question"])
        answer = body.get("answer", "") if isinstance(body, dict) else ""
        hit = next((p for p in canary["any_of"] if has_phrase(answer, p)), None)
        rows.append({"question": canary["question"], "status": status, "passed": status == 200 and hit is not None,
                     "matched": hit, "request_id": body.get("request_id") if isinstance(body, dict) else None})
    return all(row["passed"] for row in rows), rows

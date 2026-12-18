"""Lesson 10, exercise 2: retry only the workers that failed, once, within a budget.

Rerunning the whole team because one worker hit a network error pays again
for every part that already worked. Instead:

  - keep every usable report as it is
  - retry each failed task at most `max_retries` times
  - stop retrying when the money already spent reaches `budget_usd`
  - a task that still fails stays failed: the join step will name it
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Callable

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lessons" / "10"))
from contracts import Report, Task  # noqa: E402


def retry_failed(reports: list[Report], worker: Callable[[Task], Report], *,
                 max_retries: int = 1, budget_usd: float = 0.05) -> tuple[list[Report], int]:
    """Return (final reports in the same order, how many retries were run)."""
    spent = sum(r.cost_usd for r in reports)
    final, retries = list(reports), 0
    for index, report in enumerate(final):
        attempts = 0
        while not final[index].usable and attempts < max_retries and spent < budget_usd:
            again = worker(Task(report.task_id, report.question))
            attempts += 1
            retries += 1
            spent += again.cost_usd
            final[index] = again
    return final, retries

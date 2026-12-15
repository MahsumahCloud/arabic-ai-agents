"""Lesson 08, exercise 1: pass@k and pass^k, two questions about the same rows.

Run every case k times. Then ask:
  pass@k  did AT LEAST ONE of the k tries pass?   (can it ever do this?)
  pass^k  did ALL k tries pass?                   (can I rely on it every time?)

An assistant that answers members all day needs pass^k. A tool you retry by
hand until it works can live with pass@k. The gap between them is how flaky
the agent is.
"""

from __future__ import annotations

from collections import defaultdict


def tries_per_case(rows: list[dict]) -> dict[str, list[bool]]:
    tries = defaultdict(list)
    for row in rows:
        if row["scored"]:                 # truncated or refused tries are not counted either way
            tries[row["case"]].append(row["passed"])
    return dict(tries)


def reliability(rows: list[dict], k: int) -> dict:
    if k < 1:
        raise ValueError("k must be at least 1")
    tries = {case: t[:k] for case, t in tries_per_case(rows).items() if len(t) >= k}
    if not tries:
        return {"cases": 0, "pass_at_k": 0.0, "pass_hat_k": 0.0, "flaky": []}
    any_pass = [case for case, t in tries.items() if any(t)]
    all_pass = [case for case, t in tries.items() if all(t)]
    return {
        "cases": len(tries),
        "pass_at_k": len(any_pass) / len(tries),
        "pass_hat_k": len(all_pass) / len(tries),
        "flaky": sorted(set(any_pass) - set(all_pass)),   # passes sometimes: read these transcripts first
    }

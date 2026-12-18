"""Lesson 10, exercise 1: merge tasks that ask the same thing in other words.

A lead sometimes splits "how much do students pay?" and "what is the student
fee?" into two tasks. Two workers then search the same files and the join
step gets two answers to reconcile: double the cost, no new information.

We compare the key words of each pair of questions (lesson 03's
`query_terms`: no diacritics, one alef, no "al-" prefix, no stop words)
with the Jaccard measure: shared words / all words. Pairs above the
threshold are merged into the first task.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lessons" / "03"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lessons" / "10"))
from contracts import Task  # noqa: E402
from corpus import query_terms  # noqa: E402


def terms(question: str) -> set[str]:
    """Lesson 03's terms, plus one prefix it leaves: "لل" ("for the"), as in للطلاب -> طلاب."""
    out = set()
    for term in query_terms(question):
        if term.startswith("لل") and len(term) - 2 >= 3:
            term = term[2:]
        out.add(term)
    return out


def overlap(a: str, b: str) -> float:
    ta, tb = terms(a), terms(b)
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def merge_overlaps(tasks: list[Task], threshold: float = 0.5) -> tuple[list[Task], list[tuple[str, str]]]:
    """Return (kept tasks, merged pairs as (kept id, dropped id)). Order is kept."""
    kept: list[Task] = []
    merged: list[tuple[str, str]] = []
    for task in tasks:
        twin = next((k for k in kept if overlap(k.question, task.question) >= threshold), None)
        if twin is None:
            kept.append(task)
        else:
            merged.append((twin.id, task.id))
    return kept, merged

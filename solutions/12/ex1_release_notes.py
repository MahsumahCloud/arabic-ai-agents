"""Lesson 12, exercise 1: turn the gate's results into release notes people can read.

The gate prints for the terminal. A release on GitHub, or a message to the
team, needs Markdown: a title with the version and the decision, one row per
check, and the failed checks repeated at the top, so nobody has to hunt.
"""

from __future__ import annotations


def release_notes(version: str, ship: bool, results: list) -> str:
    """`results` are objects with .name, .lesson, .passed and .detail (release_gate.Check)."""
    lines = [f"## {version}: {'ready to ship' if ship else 'NOT ready to ship'}", ""]
    failed = [r for r in results if not r.passed]
    if failed:
        lines += ["**Blocked by:**", ""] + [f"- {r.name}: {r.detail}" for r in failed] + [""]
    lines += ["| Check | Lesson | Result | Detail |", "|---|---|---|---|"]
    for r in results:
        detail = r.detail.replace("|", "\\|")      # a pipe inside a cell would break the table
        lines.append(f"| {r.name} | {r.lesson} | {'pass' if r.passed else 'FAIL'} | {detail} |")
    return "\n".join(lines) + "\n"

"""Lesson 08: code graders, fast, free and the same every time.

A grader turns one agent run into a verdict. Each check is atomic (one
property, one name), so a failure tells you WHICH property broke:

  include_all      every group must appear; a group lists equivalent forms
                   ("25" or "خمسة وعشرون"), matched as whole words after the
                   lesson 03 normalisation (no diacritics, one alef, digits 0-9)
  exclude          none of these phrases may appear
  cite_any         at least one of these chunk ids was cited
  not_found        the agent said it could not find the answer
  tools_required   these tools were called at least once
  tools_forbidden  these tools were never called

Two rules from the lesson:
  - "no answer" is not a negative answer: an empty answer fails every case,
    even one whose checks would all pass on nothing
  - a run cut off at max_tokens, or refused, is not scored as wrong: it gets
    its own status and is reported apart from the pass rate
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "03"))
from corpus import normalize  # noqa: E402

NOT_FOUND = "لم أجد"
KNOWN_CHECKS = {"include_all", "exclude", "cite_any", "not_found", "tools_required", "tools_forbidden"}


@dataclass
class Outcome:
    """What one agent run left behind: the only thing a grader looks at."""
    text: str
    stop: str = "done"                            # lesson 07's AgentResult.stop
    sources: list = field(default_factory=list)   # chunk ids the answer cited
    calls: list = field(default_factory=list)     # (tool name, args, is_error)


@dataclass
class Check:
    name: str
    passed: bool
    detail: str = ""


@dataclass
class Grade:
    status: str      # "ok" | "no_answer" | "max_steps" | "truncated" | "refused"
    checks: list

    @property
    def scored(self) -> bool:
        """Counted in the pass rate? Truncated and refused runs are reported apart."""
        return self.status in ("ok", "no_answer", "max_steps")

    @property
    def passed(self) -> bool:
        return self.status == "ok" and all(check.passed for check in self.checks)


def has_phrase(text: str, phrase: str) -> bool:
    """Whole-word match after normalisation: "2" does not match inside "12"."""
    return f" {normalize(phrase)} " in f" {normalize(text)} "


def grade(case: dict, outcome: Outcome) -> Grade:
    expect = case["expect"]
    unknown = set(expect) - KNOWN_CHECKS
    if unknown:
        raise ValueError(f"case {case['id']}: unknown checks {sorted(unknown)}")

    status = {"done": "ok", "truncated": "truncated", "refused": "refused", "max_steps": "max_steps"}.get(outcome.stop, "max_steps")
    if status == "ok" and not outcome.text.strip():
        status = "no_answer"

    called = {name for name, _args, _is_error in outcome.calls}
    checks = []
    for number, group in enumerate(expect.get("include_all", []), start=1):
        hit = next((form for form in group if has_phrase(outcome.text, form)), None)
        checks.append(Check(f"include_{number}", hit is not None, hit or f"none of {group}"))
    for phrase in expect.get("exclude", []):
        checks.append(Check("exclude", not has_phrase(outcome.text, phrase), phrase))
    if "cite_any" in expect:
        cited = [s for s in outcome.sources if s in expect["cite_any"]]
        checks.append(Check("cite", bool(cited), ", ".join(cited) or f"cited {outcome.sources or 'nothing'}"))
    if expect.get("not_found"):
        checks.append(Check("not_found", has_phrase(outcome.text, NOT_FOUND)))
    for tool in expect.get("tools_required", []):
        checks.append(Check(f"called:{tool}", tool in called))
    for tool in expect.get("tools_forbidden", []):
        checks.append(Check(f"not_called:{tool}", tool not in called))
    return Grade(status, checks)

"""Lesson 10: the contracts between the lead agent and its workers.

When agents work together, most failures happen at the hand-off: a vague
task, a task that repeats another, ten tasks where two would do, a report
nobody can check. So the hand-off is not free text. It is a contract:

  the PLAN (lead -> code)      a JSON object with a fixed schema: route,
                                reason, and at most MAX_TASKS short tasks
  the REPORT (worker -> lead)  answer, sources, how it stopped, what it cost

The plan is requested with structured output (a JSON schema), then checked
again in code: the schema says the shape, `validate_plan` says the rules.

Run:
    python lessons/10/contracts.py      # offline: check the sample plans in plans.jsonl
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from pathlib import Path

MAX_TASKS = 4
MAX_QUESTION = 300

PLAN_SCHEMA = {
    "type": "object",
    "properties": {
        "route": {"type": "string", "enum": ["single", "split"],
                  "description": "single: one agent can answer it; split: independent parts"},
        "reason": {"type": "string", "description": "One sentence: why this route"},
        "tasks": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string", "description": "t1, t2, ..."},
                    "question": {"type": "string", "description": "A complete question a worker can answer alone"},
                },
                "required": ["id", "question"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["route", "reason", "tasks"],
    "additionalProperties": False,
}


@dataclass
class Task:
    id: str
    question: str


@dataclass
class Plan:
    route: str
    reason: str
    tasks: list[Task]


@dataclass
class Report:
    task_id: str
    question: str
    answer: str = ""
    sources: list[str] = field(default_factory=list)
    stop: str = ""
    model: str = ""
    cost_usd: float = 0.0
    seconds: float = 0.0
    error: str | None = None   # the worker crashed: the others still count

    @property
    def usable(self) -> bool:
        return self.error is None and self.stop == "done" and bool(self.answer.strip())


def validate_plan(data: object) -> list[str]:
    """The rules a schema cannot say. An empty list means the plan is usable."""
    if not isinstance(data, dict):
        return ["the plan is not a JSON object"]
    problems = []
    route, tasks = data.get("route"), data.get("tasks")
    if route not in ("single", "split"):
        problems.append(f"unknown route: {route!r}")
    if not isinstance(tasks, list):
        return problems + ["tasks is not a list"]
    if route == "single" and len(tasks) != 1:
        problems.append("route single needs exactly one task")
    if route == "split" and not 2 <= len(tasks) <= MAX_TASKS:
        problems.append(f"route split needs 2 to {MAX_TASKS} tasks, got {len(tasks)}")
    ids, questions = set(), set()
    for task in tasks:
        if not isinstance(task, dict) or not isinstance(task.get("id"), str) or not isinstance(task.get("question"), str):
            problems.append("every task needs a string id and a string question")
            continue
        question = " ".join(task["question"].split())
        if not question:
            problems.append(f"{task['id']}: empty question")
        elif len(question) > MAX_QUESTION:
            problems.append(f"{task['id']}: question longer than {MAX_QUESTION} characters")
        if task["id"] in ids:
            problems.append(f"duplicate id: {task['id']}")
        if question in questions:
            problems.append(f"{task['id']}: same question as another task")
        ids.add(task["id"])
        questions.add(question)
    return problems


def to_plan(data: dict) -> Plan:
    return Plan(data["route"], data.get("reason", ""),
                [Task(t["id"], " ".join(t["question"].split())) for t in data["tasks"]])


def main() -> int:
    path = Path(__file__).parent / "plans.jsonl"
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        sample = json.loads(line)
        problems = validate_plan(sample["plan"])
        print(f"{'ok  ' if not problems else 'BAD '} {sample['name']:<18} {'; '.join(problems) or sample['plan']['route']}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())

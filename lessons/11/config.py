"""Lesson 11: configuration that fails at start-up, not at 3 a.m.

Everything the service needs comes from environment variables, is checked
once when the process starts, and the process refuses to start if anything
is wrong. A typo in a model name should stop the deploy, not the tenth
member's question.

The API key is never printed, logged or returned: `describe()` only says
whether it is set.

Run:
    python lessons/11/config.py          # offline: check the current environment
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass

ALLOWED_MODELS = {"claude-opus-5-5", "claude-sonnet-5-5", "claude-haiku-5-5"}


@dataclass(frozen=True)
class Config:
    model: str
    effort: str
    port: int
    daily_budget_usd: float
    rate_per_minute: int
    max_question: int
    timeout_s: float
    key_set: bool

    def describe(self) -> dict:
        """Safe to print and to serve on /readyz: no secret in it."""
        return {
            "model": self.model, "effort": self.effort, "port": self.port,
            "daily_budget_usd": self.daily_budget_usd, "rate_per_minute": self.rate_per_minute,
            "max_question": self.max_question, "timeout_s": self.timeout_s,
            "api_key": "set" if self.key_set else "missing",
        }


class ConfigError(ValueError):
    def __init__(self, problems: list[str]):
        super().__init__("; ".join(problems))
        self.problems = problems


def _number(env: dict, name: str, default: str, kind, low, high, problems: list[str]):
    raw = env.get(name, default)
    try:
        value = kind(raw)
    except ValueError:
        problems.append(f"{name}={raw!r} is not a {kind.__name__}")
        return kind(default)
    if not low <= value <= high:
        problems.append(f"{name}={value} must be between {low} and {high}")
    return value


def load_config(env: dict | None = None, *, need_key: bool = True) -> Config:
    env = dict(os.environ if env is None else env)
    problems: list[str] = []
    model = env.get("AGENT_MODEL", "claude-opus-5-5")
    if model not in ALLOWED_MODELS:
        problems.append(f"AGENT_MODEL={model!r} is not one of {sorted(ALLOWED_MODELS)}")
    effort = env.get("AGENT_EFFORT", "low")
    if effort not in ("low", "medium", "high", "xhigh", "max"):
        problems.append(f"AGENT_EFFORT={effort!r} is not low, medium, high, xhigh or max")
    key_set = bool(env.get("ANTHROPIC_API_KEY", "").strip())
    if need_key and not key_set:
        problems.append("ANTHROPIC_API_KEY is not set (put it in the server's secret store, never in the code)")
    config = Config(
        model=model,
        effort=effort,
        port=_number(env, "PORT", "8080", int, 1024, 65535, problems),
        daily_budget_usd=_number(env, "DAILY_BUDGET_USD", "5", float, 0.01, 10_000, problems),
        rate_per_minute=_number(env, "RATE_PER_MINUTE", "6", int, 1, 600, problems),
        max_question=_number(env, "MAX_QUESTION", "500", int, 10, 4000, problems),
        timeout_s=_number(env, "TIMEOUT_S", "60", float, 5, 600, problems),
        key_set=key_set,
    )
    if problems:
        raise ConfigError(problems)
    return config


def main() -> int:
    try:
        config = load_config(need_key=False)
    except ConfigError as error:
        for problem in error.problems:
            print(f"config error: {problem}")
        return 1
    for key, value in config.describe().items():
        print(f"{key:<17} {value}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())

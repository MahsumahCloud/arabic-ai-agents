"""Lesson 12, exercise 2: after the deploy, keep it or roll it back?

The release gate decides BEFORE the deploy. After it, two signals arrive:
the canary (lesson 11, exercise 1) and the alerts (lesson 11). The rules,
written down in advance so nobody argues at 3 a.m.:

  1. the canary failed                          -> rollback, at once
  2. an alert fired in the first 30 minutes     -> rollback: the new version is the likely cause
  3. an alert fired later                       -> investigate: the cause may be elsewhere
  4. nothing for 30 minutes                     -> keep
  5. otherwise                                  -> watch (it is too early to say)
"""

from __future__ import annotations

WATCH_MINUTES = 30


def after_deploy(canary_passed: bool | None, alerts: list[str], minutes_since_deploy: float) -> tuple[str, str]:
    """Returns (decision, reason). `canary_passed` is None while the canary has not run yet."""
    if canary_passed is False:
        return "rollback", "the canary failed: known questions get wrong answers or errors"
    if alerts and minutes_since_deploy < WATCH_MINUTES:
        return "rollback", f"alert soon after the deploy: {alerts[0]}"
    if alerts:
        return "investigate", f"alert long after the deploy: {alerts[0]}"
    if canary_passed and minutes_since_deploy >= WATCH_MINUTES:
        return "keep", "canary passed and no alert during the watch window"
    return "watch", "too early to decide"

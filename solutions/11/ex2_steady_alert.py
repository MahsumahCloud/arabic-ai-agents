"""Lesson 11, exercise 2: an alert that does not flap.

A rule like "p95 above 20 s" checked every 5 minutes goes on, off, on, off
when latency hovers near 20 s. Each flip pages someone, and soon nobody
reads the pages. The cure is hysteresis:

  - fire only after `fire_after` bad windows IN A ROW
  - clear only after `clear_after` good windows in a row
  - in between, keep the current state
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class SteadyAlert:
    fire_after: int = 3
    clear_after: int = 2
    firing: bool = False
    bad_streak: int = 0
    good_streak: int = 0

    def observe(self, bad: bool) -> str | None:
        """Feed one window. Returns "fire" or "clear" when the state changes, else None."""
        if bad:
            self.bad_streak, self.good_streak = self.bad_streak + 1, 0
        else:
            self.good_streak, self.bad_streak = self.good_streak + 1, 0
        if not self.firing and self.bad_streak >= self.fire_after:
            self.firing = True
            return "fire"
        if self.firing and self.good_streak >= self.clear_after:
            self.firing = False
            return "clear"
        return None

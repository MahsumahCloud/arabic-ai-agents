"""Lesson 07, exercise 2: memory that forgets on purpose.

«I'm travelling this week» is true for a week. A note that stays forever
turns into a wrong fact. Here every note expires after ttl_days, unless it
was saved with keep=True («أنا طالب» stays).

The clock is a parameter (now), so tests never depend on today's date.
"""

from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lessons" / "07"))
from memory import MemoryStore  # noqa: E402


class ExpiringMemory(MemoryStore):
    def __init__(self, path: Path, ttl_days: int = 30):
        if ttl_days < 1:
            raise ValueError("ttl_days must be at least 1")
        super().__init__(path)
        self.ttl = timedelta(days=ttl_days)

    def remember(self, text: str, now: datetime | None = None, keep: bool = False) -> dict:
        note = super().remember(text, now)
        if keep and not note.get("keep"):
            note["keep"] = True  # the same dict object lives in self.notes
            self._save()
        return note

    def _expired(self, note: dict, now: datetime) -> bool:
        return not note.get("keep") and datetime.fromisoformat(note["saved_at"]) + self.ttl < now

    def active_chunks(self, now: datetime | None = None):
        now = now or datetime.now(timezone.utc)
        alive = {n["id"] for n in self.notes if not self._expired(n, now)}
        return [c for c in self.as_chunks() if int(c.id.split("#")[1]) in alive]

    def purge(self, now: datetime | None = None) -> int:
        """Delete expired notes from the file; returns how many went."""
        now = now or datetime.now(timezone.utc)
        before = len(self.notes)
        self.notes = [n for n in self.notes if not self._expired(n, now)]
        if len(self.notes) != before:
            self._save()
        return before - len(self.notes)

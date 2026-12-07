"""Lesson 07: long-term memory, a small notes file the agent can add to and search.

The model never writes the file directly. It asks with the `remember` tool,
and this code decides:
  - YOU approve every write (the approver returns True, nothing else counts)
  - a note is short, plain text: 3 to 300 characters
  - anything that looks like a secret is refused: API keys, passwords,
    IBANs, card-length numbers. A memory file is the worst place for them.
  - the same note twice is stored once
  - the file is written atomically (temp file, then rename)

Saved notes become chunks with ids like "memory#2", searched together with
the knowledge files, so the model cites them like any other source.
"""

from __future__ import annotations

import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent.parent / "03"))
from chunking import Chunk  # noqa: E402
from corpus import normalize  # noqa: E402

DEFAULT_PATH = Path(__file__).parent / "memory.json"   # ignored by git
MAX_NOTE = 300
MAX_NOTES = 200

_SECRETS = [
    (re.compile(r"\bsk-[A-Za-z0-9_-]{8,}"), "مفتاح API"),
    (re.compile(r"\bSA\d{2}[A-Z0-9]{18,22}\b", re.IGNORECASE), "رقم آيبان"),
    (re.compile(r"\d[\d -]{11,}\d"), "رقم طويل يشبه رقم بطاقة أو حساب"),
    (re.compile(r"(password|passwd|كلمة\s*(المرور|السر))\s*[:=]?\s*\S", re.IGNORECASE), "كلمة مرور"),
]


class NoteRejected(ValueError):
    """A note we refuse to store. The message is Arabic: it goes back to the model as a tool error."""


class MemoryStore:
    def __init__(self, path: Path = DEFAULT_PATH):
        self.path = Path(path)
        self.notes: list[dict] = []
        if self.path.exists():
            self.notes = json.loads(self.path.read_text(encoding="utf-8"))

    def remember(self, text: str, now: datetime | None = None) -> dict:
        if not isinstance(text, str):
            raise NoteRejected("الملاحظة يجب أن تكون نصاً.")
        text = " ".join(text.split())
        if not 3 <= len(text) <= MAX_NOTE:
            raise NoteRejected(f"الملاحظة يجب أن تكون بين 3 و{MAX_NOTE} حرفاً.")
        digits = normalize(text)  # Arabic-Indic digits become 0-9 before the secret check
        for pattern, label in _SECRETS:
            if pattern.search(text) or pattern.search(digits):
                raise NoteRejected(f"لن أحفظ هذه الملاحظة: فيها ما يشبه {label}. البيانات الحساسة لا تُحفظ في الذاكرة.")
        for note in self.notes:
            if normalize(note["text"]) == normalize(text):
                return note  # already known: no duplicate
        if len(self.notes) >= MAX_NOTES:
            raise NoteRejected("الذاكرة ممتلئة. احذف ملاحظات قديمة أولاً.")
        note = {
            "id": max((n["id"] for n in self.notes), default=0) + 1,
            "text": text,
            "saved_at": (now or datetime.now(timezone.utc)).isoformat(timespec="seconds"),
        }
        self.notes.append(note)
        self._save()
        return note

    def forget(self, note_id: int) -> bool:
        before = len(self.notes)
        self.notes = [n for n in self.notes if n["id"] != note_id]
        if len(self.notes) != before:
            self._save()
            return True
        return False

    def as_chunks(self) -> list[Chunk]:
        return [Chunk(f"memory#{n['id']}", "memory", f"ملاحظة محفوظة ({n['saved_at'][:10]})", n["text"]) for n in self.notes]

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.notes, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, self.path)

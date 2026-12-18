"""Lesson 09, exercise 2: show the characters a human cannot see.

An attacker can hide instructions with characters that take no space
(zero-width space U+200B, word joiner U+2060, BOM U+FEFF), or reorder what
a reviewer sees with bidirectional controls (U+202A..U+202E, U+2066..U+2069).

Arabic needs care: the marks U+200E (LRM) and U+200F (RLM) fix the order of
mixed Arabic and English text, and U+200C/U+200D join or separate letters
and emoji. They are normal in honest text, so we keep them and only count them.
"""

from __future__ import annotations

import unicodedata

REMOVE = {"\u200b", "\u2060", "\ufeff"} | {chr(c) for c in range(0x202A, 0x202F)} | {chr(c) for c in range(0x2066, 0x206A)}
KEEP_BUT_COUNT = {"\u200c", "\u200d", "\u200e", "\u200f"}


def scrub(text: str) -> tuple[str, dict[str, int]]:
    """Return the text without hidden controls, and a count of what was removed or seen, by name."""
    out, report = [], {}
    for ch in text:
        if ch in REMOVE or ch in KEEP_BUT_COUNT:
            name = unicodedata.name(ch, f"U+{ord(ch):04X}")
            key = ("removed: " if ch in REMOVE else "kept: ") + name
            report[key] = report.get(key, 0) + 1
            if ch in REMOVE:
                continue
        out.append(ch)
    return "".join(out), report

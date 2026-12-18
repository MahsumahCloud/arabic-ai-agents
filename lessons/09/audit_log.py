"""Lesson 09: an audit log you can check.

Every tool call the agent asks for becomes one JSON line: what it asked,
what the policy decided and why, whether a human approved, and how it ended.

Three properties:
  - redacted   secrets and phone numbers are replaced BEFORE writing
  - chained    each line carries the hash of the line before it, so editing
               or deleting a line in the middle breaks the chain
  - verifiable `verify()` walks the file and names the first broken line

Honest limit: someone who can rewrite the whole file can also recompute the
whole chain. In production, also copy each line to a place the agent's
server cannot edit (a log service, write-once storage), or publish the last
hash somewhere else every day. The chain tells you THAT something changed.

Run:
    python lessons/09/audit_log.py --verify lessons/09/audit.jsonl
"""

from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from guard import redact_value  # noqa: E402

GENESIS = "0" * 64
DEFAULT_PATH = Path(__file__).parent / "audit.jsonl"   # ignored by git


def _digest(prev: str, body: dict) -> str:
    canonical = json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256((prev + canonical).encode("utf-8")).hexdigest()


class AuditLog:
    def __init__(self, path: Path = DEFAULT_PATH, now=None):
        self.path = Path(path)
        self.now = now or (lambda: datetime.now(timezone.utc))
        self.seq, self.last = 0, GENESIS
        if self.path.exists():
            for line in self.path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    row = json.loads(line)
                    self.seq, self.last = row["seq"], row["hash"]

    def append(self, event: str, **fields) -> dict:
        body = {
            "seq": self.seq + 1,
            "time": self.now().isoformat(timespec="seconds"),
            "event": event,
            **redact_value(fields),
        }
        row = {**body, "prev": self.last, "hash": _digest(self.last, body)}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as handle:   # append only, never rewrite
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        self.seq, self.last = row["seq"], row["hash"]
        return row


def verify(path: Path) -> tuple[bool, int | None]:
    """(True, None) if the chain is intact, else (False, seq of the first bad line)."""
    prev, expected_seq = GENESIS, 1
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        body = {k: v for k, v in row.items() if k not in ("prev", "hash")}
        if row.get("seq") != expected_seq or row.get("prev") != prev or row.get("hash") != _digest(prev, body):
            return False, expected_seq
        prev, expected_seq = row["hash"], expected_seq + 1
    return True, None


def main(argv: list[str]) -> int:
    path = Path(argv[2]) if len(argv) >= 3 and argv[1] == "--verify" else DEFAULT_PATH
    if not path.exists():
        print(f"no log at {path}")
        return 0
    ok, bad = verify(path)
    print("chain intact" if ok else f"chain broken at line {bad}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main(sys.argv))

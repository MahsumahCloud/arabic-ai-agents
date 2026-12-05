"""Lesson 06, exercise 1: add a tool to the MCP server without touching it.

A new tool is three things: a function, a definition with an input schema,
and an entry in the handler table. The protocol code stays exactly the same.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lessons" / "06"))
import mcp_server as server  # noqa: E402

_WORD = re.compile(r"[ء-يA-Za-z0-9٠-٩]+")


def word_count(args: dict) -> str:
    text = server._text_arg(args, "text")
    words = _WORD.findall(server._TASHKEEL.sub("", text))
    return str(len(words))


WORD_COUNT = {
    "name": "word_count",
    "title": "عدّ الكلمات",
    "description": "يعدّ كلمات نص عربي أو إنجليزي، ويتجاهل التشكيل وعلامات الترقيم. "
    "استعمله حين يسأل المستخدم عن طول نص أو عدد كلماته.",
    "inputSchema": {
        "type": "object",
        "properties": {"text": {"type": "string", "description": "النص"}},
        "required": ["text"],
        "additionalProperties": False,
    },
}

TOOLS = server.TOOLS + [WORD_COUNT]
HANDLERS = {**server.HANDLERS, "word_count": word_count}


def handle(message: dict):
    return server.handle(message, TOOLS, HANDLERS)


if __name__ == "__main__":
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    import json

    for line in sys.stdin:
        if line.strip():
            reply = handle(json.loads(line))
            if reply is not None:
                print(json.dumps(reply, ensure_ascii=False), flush=True)

"""Lesson 06: an MCP tool server, from scratch, with no framework.

It speaks MCP revision 2026-07-28 over the stdio transport:
  - one JSON-RPC message per line on stdin, one reply per line on stdout
  - stdout carries MCP messages ONLY; logs go to stderr
  - the protocol is stateless: every request carries its protocol version and
    the client's capabilities in params._meta, and the server checks them on
    every request instead of remembering anything from earlier requests

Three methods:
  server/discover  supported versions, capabilities, identity
  tools/list       the tools, each with a JSON Schema for its input
  tools/call       run one tool

Two kinds of error, kept apart on purpose:
  protocol error   a JSON-RPC "error" (bad request, unknown tool, ...)
  tool error       a normal result with isError: true, written for the model
                   so it can correct its input and try again

Run it by hand (it waits for JSON lines on stdin; Ctrl+D to stop):
    python lessons/06/mcp_server.py
Normally a client starts it for you: see mcp_client.py.
"""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Callable
from zoneinfo import ZoneInfo

PROTOCOL_VERSION = "2026-07-28"
SUPPORTED_VERSIONS = [PROTOCOL_VERSION]
SERVER_INFO = {"name": "arabic-desk", "version": "0.6.0"}
META = "io.modelcontextprotocol/"

# JSON-RPC codes used here (the last one is defined by MCP itself).
PARSE_ERROR = -32700
INVALID_REQUEST = -32600
METHOD_NOT_FOUND = -32601
INVALID_PARAMS = -32602
UNSUPPORTED_VERSION = -32022

VAT_RATE = Decimal("0.15")  # Saudi VAT, as in lesson 04
MAX_TEXT = 5000             # tool inputs are bounded: validate everything


class ToolInputError(ValueError):
    """Bad input to a tool. Becomes a tool error (isError: true), in Arabic."""


# ---- the tools: plain functions, no protocol in them ------------------------

_TASHKEEL = re.compile("[ً-ْٰـ]")
_ARABIC_INDIC = str.maketrans("٠١٢٣٤٥٦٧٨٩٫", "0123456789.")


def _text_arg(args: dict, key: str) -> str:
    value = args.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ToolInputError(f"الحقل «{key}» مطلوب، ويجب أن يكون نصاً غير فارغ.")
    if len(value) > MAX_TEXT:
        raise ToolInputError(f"النص أطول من {MAX_TEXT} حرف.")
    return value


def normalize_arabic(args: dict) -> str:
    text = _text_arg(args, "text")
    text = _TASHKEEL.sub("", text)
    text = re.sub("[إأآٱ]", "ا", text)
    text = text.replace("ى", "ي").translate(_ARABIC_INDIC)
    return " ".join(text.split())


def vat_total(args: dict) -> str:
    raw = args.get("amount")
    if isinstance(raw, bool) or not isinstance(raw, (str, int, float)):
        raise ToolInputError("الحقل «amount» مطلوب: رقم أو نص رقمي، مثل 250 أو «٢٥٠».")
    try:
        amount = Decimal(str(raw).strip().translate(_ARABIC_INDIC))
    except InvalidOperation:
        raise ToolInputError(f"«{raw}» ليس رقماً.") from None
    if not amount.is_finite() or amount < 0:
        raise ToolInputError("المبلغ يجب أن يكون رقماً موجباً.")
    cents = Decimal("0.01")
    net = amount.quantize(cents, ROUND_HALF_UP)
    vat = (net * VAT_RATE).quantize(cents, ROUND_HALF_UP)
    return json.dumps({"net": str(net), "vat": str(vat), "total": str(net + vat)}, ensure_ascii=False)


def riyadh_time(args: dict, now: Callable[[], datetime] | None = None) -> str:
    if args:
        raise ToolInputError("هذه الأداة لا تأخذ أي مدخلات.")
    moment = (now or (lambda: datetime.now(timezone.utc)))()
    return moment.astimezone(ZoneInfo("Asia/Riyadh")).strftime("%Y-%m-%d %H:%M (Asia/Riyadh)")


# What tools/list returns. Names: letters, digits, "_", "-", "." only.
TOOLS = [
    {
        "name": "normalize_arabic",
        "title": "توحيد الكتابة العربية",
        "description": "يحذف التشكيل والتطويل، ويوحّد صور الألف، ويحوّل الأرقام الهندية إلى 0-9. "
        "استعمله قبل مقارنة نصّين عربيين أو البحث فيهما.",
        "inputSchema": {
            "type": "object",
            "properties": {"text": {"type": "string", "description": "النص العربي"}},
            "required": ["text"],
            "additionalProperties": False,
        },
    },
    {
        "name": "vat_total",
        "title": "ضريبة القيمة المضافة",
        "description": "يحسب ضريبة القيمة المضافة في السعودية (15٪) على مبلغ قبل الضريبة، "
        "ويعيد المبلغ والضريبة والإجمالي بهللتين بعد الفاصلة.",
        "inputSchema": {
            "type": "object",
            "properties": {"amount": {"type": "string", "description": "المبلغ قبل الضريبة، مثل 250 أو ٢٥٠"}},
            "required": ["amount"],
            "additionalProperties": False,
        },
    },
    {
        "name": "riyadh_time",
        "title": "الوقت في الرياض",
        "description": "يعيد التاريخ والوقت الآن بتوقيت الرياض. استعمله لكل سؤال عن «الآن» أو «اليوم».",
        "inputSchema": {"type": "object", "additionalProperties": False},
    },
]

HANDLERS: dict[str, Callable[[dict], str]] = {
    "normalize_arabic": normalize_arabic,
    "vat_total": vat_total,
    "riyadh_time": riyadh_time,
}


# ---- the protocol: requests in, results or errors out -----------------------

class ProtocolError(Exception):
    def __init__(self, code: int, message: str, data=None):
        super().__init__(message)
        self.code, self.message, self.data = code, message, data


def _check_meta(params: dict) -> None:
    """Every request must say which version it speaks and what the client can do."""
    meta = params.get("_meta")
    if not isinstance(meta, dict):
        raise ProtocolError(INVALID_PARAMS, "missing params._meta")
    version = meta.get(META + "protocolVersion")
    if not isinstance(version, str):
        raise ProtocolError(INVALID_PARAMS, f"missing _meta {META}protocolVersion")
    if not isinstance(meta.get(META + "clientCapabilities"), dict):
        raise ProtocolError(INVALID_PARAMS, f"missing _meta {META}clientCapabilities")
    if version not in SUPPORTED_VERSIONS:
        raise ProtocolError(
            UNSUPPORTED_VERSION,
            "Unsupported protocol version",
            {"supported": SUPPORTED_VERSIONS, "requested": version},
        )


def _complete(fields: dict) -> dict:
    return {"resultType": "complete", **fields, "_meta": {META + "serverInfo": SERVER_INFO}}


def _call_tool(params: dict, handlers: dict) -> dict:
    name = params.get("name")
    if name not in handlers:
        raise ProtocolError(INVALID_PARAMS, f"Unknown tool: {name}")
    arguments = params.get("arguments", {})
    if not isinstance(arguments, dict):
        raise ProtocolError(INVALID_PARAMS, "arguments must be an object")
    try:
        output = handlers[name](arguments)
    except ToolInputError as error:
        # A tool error is a RESULT, not a protocol error: the model reads it and retries.
        return _complete({"content": [{"type": "text", "text": str(error)}], "isError": True})
    return _complete({"content": [{"type": "text", "text": output}], "isError": False})


def handle(message: dict, tools: list[dict] | None = None, handlers: dict | None = None) -> dict | None:
    """One JSON-RPC message in, one reply out (None for a notification)."""
    tools = TOOLS if tools is None else tools
    handlers = HANDLERS if handlers is None else handlers
    if not isinstance(message, dict) or message.get("jsonrpc") != "2.0" or not isinstance(message.get("method"), str):
        return {"jsonrpc": "2.0", "id": None, "error": {"code": INVALID_REQUEST, "message": "Invalid Request"}}
    if "id" not in message:
        return None  # a notification: the receiver never replies
    request_id = message["id"]
    if request_id is None or isinstance(request_id, bool) or not isinstance(request_id, (str, int)):
        return {"jsonrpc": "2.0", "id": None, "error": {"code": INVALID_REQUEST, "message": "id must be a string or integer"}}

    params = message.get("params") or {}
    try:
        if not isinstance(params, dict):
            raise ProtocolError(INVALID_PARAMS, "params must be an object")
        method = message["method"]
        if method not in ("server/discover", "tools/list", "tools/call"):
            raise ProtocolError(METHOD_NOT_FOUND, f"Method not found: {method}")
        _check_meta(params)
        if method == "server/discover":
            result = _complete({"supportedVersions": SUPPORTED_VERSIONS, "capabilities": {"tools": {}}})
        elif method == "tools/list":
            result = _complete({"tools": tools})  # same order every time: cache-friendly
        else:
            result = _call_tool(params, handlers)
    except ProtocolError as error:
        body = {"code": error.code, "message": error.message}
        if error.data is not None:
            body["data"] = error.data
        return {"jsonrpc": "2.0", "id": request_id, "error": body}
    return {"jsonrpc": "2.0", "id": request_id, "result": result}


def serve(stdin=None, stdout=None, stderr=None) -> None:
    """The stdio loop: read a line, answer on one line, until stdin closes."""
    stdin, stdout, stderr = stdin or sys.stdin, stdout or sys.stdout, stderr or sys.stderr
    print(f"[{SERVER_INFO['name']}] ready, MCP {PROTOCOL_VERSION}", file=stderr, flush=True)
    for line in stdin:
        if not line.strip():
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            reply = {"jsonrpc": "2.0", "id": None, "error": {"code": PARSE_ERROR, "message": "Parse error"}}
        else:
            reply = handle(message)
        if reply is not None:
            # ensure_ascii=False keeps Arabic readable; json.dumps never emits a raw newline.
            stdout.write(json.dumps(reply, ensure_ascii=False) + "\n")
            stdout.flush()
    print(f"[{SERVER_INFO['name']}] stdin closed, bye", file=stderr, flush=True)


if __name__ == "__main__":
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    serve()

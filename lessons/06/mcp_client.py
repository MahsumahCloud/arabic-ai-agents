"""Lesson 06: an MCP client, and an agent that uses an MCP server's tools.

The client:
  - starts the server as a subprocess (the stdio transport)
  - writes one JSON-RPC request per line, reads one reply per line
  - puts the protocol version and its capabilities in params._meta on EVERY
    request, because the protocol is stateless
  - turns the server's tools into Claude tool definitions

The agent is the tool loop from lesson 02, with one change: a tool call is
not run locally, it is forwarded to the MCP server with tools/call. Before
forwarding, the client asks YOUR approver. The allow-list lives here, in the
client: never trust a server's own claim that a tool is harmless.

Run:
    python lessons/06/mcp_client.py                       # list tools, offline
    python lessons/06/mcp_client.py --call vat_total '{"amount": "٢٥٠"}'
    python lessons/06/mcp_client.py --ask "كم الإجمالي مع الضريبة لمبلغ ٢٥٠ ريالاً؟"   # needs ANTHROPIC_API_KEY
"""

from __future__ import annotations

import itertools
import json
import os
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

HERE = Path(__file__).parent
SERVER = HERE / "mcp_server.py"
PROTOCOL_VERSION = "2026-07-28"
CLIENT_INFO = {"name": "lesson-06-client", "version": "0.6.0"}
META = "io.modelcontextprotocol/"
DEFAULT_MODEL = "claude-opus-5-5"

SYSTEM = (
    "أنت مساعد عربي دقيق. أدواتك تأتي من خادم MCP. استعمل الأداة المناسبة بدلاً من التخمين، "
    "وإن أعادت الأداة خطأً فصحّح المدخلات وحاول مرة واحدة، أو اشرح السبب. أجب بالعربية الفصحى."
)


class MCPError(RuntimeError):
    """A JSON-RPC error from the server (a protocol error, not a tool error)."""

    def __init__(self, code: int, message: str, data=None):
        super().__init__(f"{code}: {message}")
        self.code, self.data = code, data


class StdioTransport:
    """Starts the server and talks to it, one JSON line each way."""

    def __init__(self, command: list[str] | None = None, timeout: float = 10.0):
        self.command = command or [sys.executable, str(SERVER)]
        self.timeout = timeout
        self.process: subprocess.Popen | None = None

    def __enter__(self):
        env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
        self.process = subprocess.Popen(
            self.command,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,  # the server's logs; a real client may show them
            text=True,
            encoding="utf-8",
            env=env,
        )
        return self

    def send(self, message: dict) -> dict:
        assert self.process and self.process.stdin and self.process.stdout
        self.process.stdin.write(json.dumps(message, ensure_ascii=False) + "\n")
        self.process.stdin.flush()
        line = self.process.stdout.readline()
        if not line:
            raise MCPError(-1, "server closed its output")
        return json.loads(line)

    def __exit__(self, *exc):
        # Graceful shutdown: close stdin, wait, and only then force it.
        if self.process:
            self.process.stdin.close()
            try:
                self.process.wait(timeout=self.timeout)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
            self.process.stdout.close()
        return False


class InProcessTransport:
    """Same messages, no subprocess: calls the server's handle() directly (for tests)."""

    def __init__(self, handle: Callable[[dict], dict]):
        self.handle = handle

    def __enter__(self):
        return self

    def send(self, message: dict) -> dict:
        # A JSON round trip, so nothing passes that couldn't cross a real pipe.
        return json.loads(json.dumps(self.handle(json.loads(json.dumps(message)))))

    def __exit__(self, *exc):
        return False


class MCPClient:
    def __init__(self, transport, version: str = PROTOCOL_VERSION):
        self.transport = transport
        self.version = version
        self._ids = itertools.count(1)

    def request(self, method: str, params: dict | None = None) -> dict:
        params = dict(params or {})
        params["_meta"] = {
            META + "protocolVersion": self.version,
            META + "clientInfo": CLIENT_INFO,
            META + "clientCapabilities": {},
        }
        request_id = next(self._ids)
        reply = self.transport.send({"jsonrpc": "2.0", "id": request_id, "method": method, "params": params})
        if reply.get("id") != request_id:
            raise MCPError(-1, f"reply id {reply.get('id')!r} does not match request id {request_id}")
        if "error" in reply:
            error = reply["error"]
            raise MCPError(error["code"], error["message"], error.get("data"))
        result = reply["result"]
        if result.get("resultType", "complete") != "complete":
            raise MCPError(-1, f"unsupported resultType: {result['resultType']}")
        return result

    def discover(self) -> dict:
        return self.request("server/discover")

    def list_tools(self) -> list[dict]:
        return self.request("tools/list")["tools"]

    def call_tool(self, name: str, arguments: dict) -> tuple[str, bool]:
        result = self.request("tools/call", {"name": name, "arguments": arguments})
        text = "".join(item["text"] for item in result.get("content", []) if item.get("type") == "text")
        return text, bool(result.get("isError", False))


def to_claude_tools(mcp_tools: list[dict]) -> list[dict]:
    """MCP's inputSchema becomes Claude's input_schema; the rest stays the same."""
    return [
        {"name": t["name"], "description": t.get("description", ""), "input_schema": t["inputSchema"]}
        for t in mcp_tools
    ]


def allow_list(*names: str) -> Callable[[str, dict], bool]:
    """An approver: only these tools run without asking. Decided by YOU, not the server."""
    allowed = frozenset(names)
    return lambda name, args: name in allowed


def ask_in_terminal(name: str, args: dict) -> bool:
    answer = input(f"الوكيل يريد استدعاء {name} بالمدخلات {json.dumps(args, ensure_ascii=False)}. أوافق؟ (نعم/لا): ")
    return answer.strip() in ("نعم", "y", "yes")


@dataclass
class AgentResult:
    text: str
    stop: str  # "done" | "max_steps" | "truncated" | "refused" | "unexpected:<reason>"
    steps: int
    calls: list = field(default_factory=list)  # (name, args, text, is_error, approved)


def run_agent(client, mcp: MCPClient, prompt: str, approve: Callable[[str, dict], bool], *,
              model: str | None = None, max_steps: int = 8) -> AgentResult:
    model = model or os.environ.get("AGENT_MODEL", DEFAULT_MODEL)
    tools = to_claude_tools(mcp.list_tools())  # fetched once, same order each time
    messages: list = [{"role": "user", "content": prompt}]
    calls: list = []

    for step in range(1, max_steps + 1):
        response = client.messages.create(
            model=model,
            max_tokens=16000,
            system=SYSTEM,
            tools=tools,
            output_config={"effort": os.environ.get("AGENT_EFFORT", "low")},
            messages=messages,
        )
        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason == "tool_use":
            results = []
            for block in response.content:
                if block.type != "tool_use":
                    continue
                if approve(block.name, block.input) is True:
                    text, is_error = mcp.call_tool(block.name, block.input)
                    calls.append((block.name, block.input, text, is_error, True))
                else:
                    text, is_error = "رفض المستخدم هذا الاستدعاء.", True
                    calls.append((block.name, block.input, text, is_error, False))
                results.append({"type": "tool_result", "tool_use_id": block.id, "content": text, "is_error": is_error})
            messages.append({"role": "user", "content": results})
            continue

        text = "".join(b.text for b in response.content if b.type == "text")
        stop = {"end_turn": "done", "stop_sequence": "done", "max_tokens": "truncated", "refusal": "refused"}
        return AgentResult(text, stop.get(response.stop_reason, f"unexpected:{response.stop_reason}"), step, calls)

    return AgentResult("", "max_steps", max_steps, calls)


def main(argv: list[str]) -> int:
    with StdioTransport() as transport:
        mcp = MCPClient(transport)
        info = mcp.discover()
        server = info["_meta"][META + "serverInfo"]
        print(f"server: {server['name']} {server['version']} | versions: {', '.join(info['supportedVersions'])}")

        if len(argv) >= 4 and argv[1] == "--call":
            text, is_error = mcp.call_tool(argv[2], json.loads(argv[3]))
            print(("tool error: " if is_error else "result: ") + text)
            return 1 if is_error else 0

        if len(argv) >= 3 and argv[1] == "--ask":
            import anthropic

            result = run_agent(anthropic.Anthropic(), mcp, argv[2], ask_in_terminal)
            for name, args, text, is_error, approved in result.calls:
                flag = "refused" if not approved else ("error" if is_error else "ok")
                print(f"[mcp:{flag}] {name}({json.dumps(args, ensure_ascii=False)}) -> {text[:80]}")
            print(f"\n[stop: {result.stop}, steps: {result.steps}]\n")
            print(result.text)
            return 0

        for tool in mcp.list_tools():
            print(f"- {tool['name']}: {tool['title']}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main(sys.argv))

"""Lesson 12: the capstone assistant, assembled from the course. Almost nothing here is new.

    lesson 07  the agent that answers from the club's files, with citations
    lesson 09  the chained, redacted audit log: every tool call is written down
    lesson 11  the service around it: config, guards, budget, status codes, logs

In service mode the assistant never writes a member's memory: every
`remember` request is refused, and the refusal is logged (spec, م-2).

Run:
    python lessons/12/assistant.py --ask "متى يغلق تسجيل الهاكاثون؟"   # needs ANTHROPIC_API_KEY
    python lessons/12/assistant.py --serve                          # needs ANTHROPIC_API_KEY; 127.0.0.1:$PORT
    python lessons/12/release_gate.py                               # offline: may we ship?
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for lesson in ("07", "09", "11"):
    sys.path.insert(0, str(ROOT / lesson))
from audit_log import AuditLog  # noqa: E402
from config import Config, ConfigError, load_config  # noqa: E402
from memory import MemoryStore  # noqa: E402
from rag_agent import Library, run_agent  # noqa: E402
from service import Service  # noqa: E402

AUDIT_PATH = Path(__file__).parent / "audit.jsonl"   # ignored by git


class AuditedLibrary(Library):
    """Lesson 07's library, unchanged, except that every tool call leaves a line in the audit log."""

    def __init__(self, store: MemoryStore, log: AuditLog, request_id: str = "-"):
        self.log, self.request_id = log, request_id
        super().__init__(store)

    def search_tool(self, args: dict):
        content, is_error = super().search_tool(args)
        hits = len(content) if isinstance(content, list) else 0
        self.log.append("tool", request=self.request_id, tool="search_knowledge", args=args, hits=hits, is_error=is_error)
        return content, is_error


def capstone_agent_factory(log: AuditLog):
    """Returns the `agent(client, question, config)` function that lesson 11's Service calls."""

    def agent(client, question: str, config: Config):
        request_id = f"q{log.seq + 1}"

        def refuse_memory(name: str, args: dict) -> bool:
            log.append("approval", request=request_id, tool=name, args=args, approved=False,
                       reason="service mode: memory writes are off")
            return False

        with tempfile.TemporaryDirectory() as tmp:
            library = AuditedLibrary(MemoryStore(Path(tmp) / "memory.json"), log, request_id)
            result = run_agent(client, library, question, refuse_memory, model=config.model)
        log.append("finish", request=request_id, stop=result.stop, sources=result.sources, steps=result.steps)
        return result

    return agent


def make_service(config: Config, client, log: AuditLog | None = None, **kwargs) -> Service:
    return Service(config, client, agent=capstone_agent_factory(log or AuditLog(AUDIT_PATH)), **kwargs)


def main(argv: list[str]) -> int:
    if len(argv) >= 2 and argv[1] in ("--ask", "--serve"):
        try:
            config = load_config()
        except ConfigError as error:
            print("\n".join(f"config error: {p}" for p in error.problems), file=sys.stderr)
            return 1
        import anthropic

        client = anthropic.Anthropic(timeout=config.timeout_s, max_retries=2)
        service = make_service(config, client)
        if argv[1] == "--ask" and len(argv) >= 3:
            status, body = service.handle("POST", "/ask", json.dumps({"question": argv[2]}).encode("utf-8"), "cli")
            print(status, json.dumps(body, ensure_ascii=False, indent=2))
            return 0 if status == 200 else 1
        from server import make_handler, ThreadingHTTPServer  # lesson 11's thin layer

        httpd = ThreadingHTTPServer(("127.0.0.1", config.port), make_handler(service))
        print(json.dumps({"event": "start", **config.describe()}, ensure_ascii=False), flush=True)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            httpd.server_close()
        return 0
    print("offline: python lessons/12/release_gate.py   |   online: --ask \"...\" or --serve (needs ANTHROPIC_API_KEY)")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main(sys.argv))

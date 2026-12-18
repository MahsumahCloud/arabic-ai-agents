"""Lesson 11: a thin HTTP layer around Service.handle(), using only the standard library.

It does three jobs and nothing else:
  - refuse bodies larger than MAX_BODY before reading them
  - pass method, path, body and a client id to Service.handle()
  - stop cleanly on Ctrl-C or SIGTERM (finish the requests in flight)

Put it behind a reverse proxy that terminates HTTPS. Never expose it
directly to the internet, and never run it as root.

Run:
    python lessons/11/server.py --check     # offline: validate the configuration and exit
    python lessons/11/server.py             # needs ANTHROPIC_API_KEY; listens on 127.0.0.1:$PORT

Then, in another terminal:
    curl -s localhost:8080/healthz
    curl -s -X POST localhost:8080/ask -H 'Content-Type: application/json' -d '{"question": "متى يغلق تسجيل الهاكاثون؟"}'
"""

from __future__ import annotations

import json
import signal
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from config import ConfigError, load_config  # noqa: E402
from service import Service  # noqa: E402

MAX_BODY = 8 * 1024


def make_handler(service: Service):
    class Handler(BaseHTTPRequestHandler):
        server_version = "club-assistant"
        sys_version = ""

        def _send(self, status: int, payload: dict) -> None:
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _client_id(self) -> str:
            # Behind a trusted proxy, use the header it sets; otherwise the socket address.
            return self.headers.get("X-Client-Id") or self.client_address[0]

        def do_GET(self):
            self._send(*service.handle("GET", self.path, b"", self._client_id()))

        def do_POST(self):
            length = int(self.headers.get("Content-Length") or 0)
            if length > MAX_BODY:
                self._send(413, {"error": "الطلب أكبر من المسموح."})
                return
            self._send(*service.handle("POST", self.path, self.rfile.read(length), self._client_id()))

        def log_message(self, *args):   # Service already writes one structured line per request
            pass

    return Handler


def main(argv: list[str]) -> int:
    try:
        config = load_config(need_key="--check" not in argv)
    except ConfigError as error:
        for problem in error.problems:
            print(f"config error: {problem}", file=sys.stderr)
        return 1
    if "--check" in argv:
        print(json.dumps(config.describe(), ensure_ascii=False, indent=2))
        return 0

    import anthropic

    client = anthropic.Anthropic(timeout=config.timeout_s, max_retries=2)
    httpd = ThreadingHTTPServer(("127.0.0.1", config.port), make_handler(Service(config, client)))
    httpd.daemon_threads = False          # let requests in flight finish on shutdown
    signal.signal(signal.SIGTERM, lambda *_: threading.Thread(target=httpd.shutdown).start())
    print(json.dumps({"event": "start", **config.describe()}, ensure_ascii=False), flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
        print(json.dumps({"event": "stop"}), flush=True)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main(sys.argv))

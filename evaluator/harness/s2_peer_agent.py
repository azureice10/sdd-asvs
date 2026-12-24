"""Minimal peer-S2 HTTP client daemon running inside client-s2's isolated network namespace.

Executes real HTTP requests from client-s2 directly to http://web:80 over the user-defined
Docker bridge so Nginx observes client-s2's actual socket REMOTE_ADDR (distinct from S1).
"""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
import httpx

JARS: dict[str, httpx.Client] = {}


def get_client(jar_id: str) -> httpx.Client:
    if jar_id not in JARS:
        JARS[jar_id] = httpx.Client(base_url="http://web", follow_redirects=False, timeout=30.0)
    return JARS[jar_id]


class PeerHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:
        return

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8")) if length else {}

        if self.path == "/reset":
            for c in JARS.values():
                c.close()
            JARS.clear()
            self._send(200, {"ok": True})
            return

        if self.path == "/request":
            jar_id = body.get("jar_id", "default")
            method = body["method"].upper()
            path = body["path"]
            data = body.get("data")
            headers = body.get("headers") or {}
            client = get_client(jar_id)
            resp = client.request(method, path, data=data, headers=headers)
            cookies_dict = {k: v for k, v in client.cookies.items()}
            self._send(
                200,
                {
                    "status_code": resp.status_code,
                    "headers": dict(resp.headers),
                    "set_cookie": resp.headers.get_list("set-cookie"),
                    "text": resp.text,
                    "cookies": cookies_dict,
                },
            )
            return

        self._send(404, {"error": "unknown endpoint"})

    def _send(self, status: int, payload: dict) -> None:
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


if __name__ == "__main__":
    HTTPServer(("0.0.0.0", 8888), PeerHandler).serve_forever()

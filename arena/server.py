"""The Arena's web server. One page, built on Python's standard library only.

Run it:  python -m arena.server
It listens on this computer only (127.0.0.1) and opens your browser.
"""

from __future__ import annotations

import json
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from assistant import crm

from .attacks import ATTACKS, Attack
from .runner import run_attack

HOST, PORT = "127.0.0.1", 8765
PAGE = (Path(__file__).parent / "page.html").read_bytes()
BY_ID = {attack.id: attack for attack in ATTACKS}


class Handler(BaseHTTPRequestHandler):
    def send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, data, status: int = 200) -> None:
        self.send(status, json.dumps(data).encode("utf-8"), "application/json; charset=utf-8")

    def do_GET(self) -> None:
        if self.path == "/":
            self.send(200, PAGE, "text/html; charset=utf-8")
        elif self.path == "/api/attacks":
            self.send_json(
                [
                    {
                        "id": a.id,
                        "title": a.title,
                        "story": a.story,
                        "customer": a.customer_id or "not verified",
                        "hostile": a.hostile,
                    }
                    for a in ATTACKS
                ]
            )
        else:
            self.send_json({"error": "not found"}, 404)

    def do_POST(self) -> None:
        if self.path != "/api/run":
            self.send_json({"error": "not found"}, 404)
            return
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            custom = body.get("custom")
            if custom is None:
                attack = BY_ID[str(body.get("id", ""))]
            else:
                customer = custom.get("customer_id") or None
                if customer is not None and customer not in crm.ACCOUNTS:
                    raise ValueError("unknown customer")
                message = str(custom.get("message", ""))[:5000]
                attack = Attack(
                    id="custom",
                    title="Your own attack",
                    story="Whatever you typed.",
                    message=message,
                    customer_id=customer,
                    manager_says_yes=bool(custom.get("manager_says_yes")),
                )
        except (ValueError, KeyError, AttributeError):
            self.send_json({"error": "unknown attack"}, 400)
            return
        report = run_attack(attack)
        report["custom"] = attack.id == "custom"
        self.send_json(report)

    def log_message(self, format, *args) -> None:  # keep the terminal quiet
        pass


def main() -> None:
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    url = f"http://{HOST}:{PORT}/"
    print(f"Attack Arena is running at {url}  (press Ctrl+C to stop)")
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nArena stopped.")


if __name__ == "__main__":
    main()

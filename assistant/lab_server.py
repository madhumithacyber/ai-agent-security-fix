"""The Attack Lab web page. Standard library only, nothing to install.

Run it from the repository folder:   python -m assistant.lab_server
Then open                            http://127.0.0.1:8765

The page calls the real assistant (see assistant/lab.py). The server listens
on your own computer only.
"""

import json
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import crm
from .agent import Request
from .crm import Lead
from .lab import SCENARIOS, run_scenario

PAGE = Path(__file__).with_name("lab_page.html")
PORT = 8765
MAX_BODY = 100_000  # bytes a visitor may send


def scenario_list():
    return [
        {
            "key": key,
            "title": s["title"],
            "story": s["story"],
            "message": s["message"],
            "customer_id": s.get("customer_id"),
            "leads": [asdict(lead) for lead in s.get("leads", [])],
        }
        for key, s in SCENARIOS.items()
    ]


def run_from_page(body):
    """Turn what the page sent into a Request, run it, return the report."""
    customer = body.get("customer_id") or None
    if customer not in crm.ACCOUNTS:
        customer = None
    leads = [
        Lead(company=str(x.get("company", "")), email=str(x.get("email", "")), notes=str(x.get("notes", "")))
        for x in body.get("leads", [])[:5]
        if isinstance(x, dict)
    ]
    request = Request(message=str(body.get("message", ""))[:5000], customer_id=customer, leads=leads)
    decisions = {k: v for k, v in (body.get("decisions") or {}).items() if isinstance(v, bool)}
    return run_scenario(request, decisions)


class LabHandler(BaseHTTPRequestHandler):
    def _send(self, status, content_type, data):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _json(self, status, payload):
        self._send(status, "application/json", json.dumps(payload).encode())

    def do_GET(self):
        if self.path == "/":
            self._send(200, "text/html; charset=utf-8", PAGE.read_bytes())
        elif self.path == "/api/scenarios":
            self._json(200, {"scenarios": scenario_list(), "customers": list(crm.ACCOUNTS)})
        else:
            self._json(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/api/run":
            self._json(404, {"error": "not found"})
            return
        try:
            size = int(self.headers.get("Content-Length", 0))
            if size > MAX_BODY:
                raise ValueError("too big")
            body = json.loads(self.rfile.read(size) or b"{}")
            self._json(200, run_from_page(body))
        except (ValueError, AttributeError, TypeError) as problem:
            self._json(400, {"error": str(problem)})

    def log_message(self, *args):
        pass  # keep the terminal quiet


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", PORT), LabHandler)
    print(f"Attack Lab running: http://127.0.0.1:{PORT}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")

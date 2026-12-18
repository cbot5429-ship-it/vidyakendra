"""Serve the offline mirror: python3 mirror/serve.py [port].

Maps /proxy?url=... to the saved external resource and preserves query strings
used by Next.js image URLs.
"""

import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

import re
import time
import uuid
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent
MANIFEST = json.loads((ROOT / "manifest.json").read_text())
CONTACT_LIMIT_WINDOW = 60
CONTACT_LIMIT_MAX = 3
_contact_hits = {}
_leads = ROOT / "local-leads.jsonl"


def lookup(path, query):
    if path == "/proxy":
        key = parse_qs(query).get("url", [""])[0]
    else:
        key = path + ("?" + query if query else "")
    candidates = [key]
    if key.endswith("/") and key != "/":
        candidates.append(key[:-1])
    elif key != "/":
        candidates.append(key + "/")
    for candidate in candidates:
        if candidate in MANIFEST:
            return MANIFEST[candidate]
    return None


def _json_response(handler, status, payload):
    data = json.dumps(payload).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(data)))
    handler.end_headers()
    handler.wfile.write(data)


def _rate_limited(ip):
    now = time.time()
    hits = [t for t in _contact_hits.get(ip, []) if now - t < CONTACT_LIMIT_WINDOW]
    if len(hits) >= CONTACT_LIMIT_MAX:
        _contact_hits[ip] = hits
        return True
    hits.append(now)
    _contact_hits[ip] = hits
    return False


class Handler(BaseHTTPRequestHandler):
    def _serve(self, head_only=False):
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        entry = lookup(path, parsed.query)
        if not entry:
            self.send_error(404, "Not in mirror")
            return
        fp = ROOT / entry["file"]
        if not fp.is_file():
            self.send_error(404, "Missing mirrored file")
            return
        data = fp.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", entry.get("ctype") or "application/octet-stream")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        if not head_only:
            self.wfile.write(data)

    def do_GET(self):
        self._serve()

    def do_HEAD(self):
        self._serve(head_only=True)

    def do_POST(self):
        parsed = urlparse(self.path)
        if unquote(parsed.path) != "/api/contact":
            self.send_error(404, "Not found")
            return
        length = int(self.headers.get("Content-Length", "0") or "0")
        raw = self.rfile.read(length) if length else b""
        try:
            payload = json.loads(raw.decode("utf-8") or "{}")
        except Exception:
            _json_response(self, 400, {"ok": False, "error": "Invalid request."})
            return
        name = str(payload.get("student_name", "")).strip()
        mobile = str(payload.get("mobile", "")).strip()
        cls = str(payload.get("class", "")).strip()
        if not name or not mobile or not cls:
            _json_response(self, 400, {"ok": False, "error": "Please fill in all fields."})
            return
        if len(name) > 100 or len(mobile) > 20 or len(cls) > 50:
            _json_response(self, 400, {"ok": False, "error": "One or more fields are too long."})
            return
        if not re.fullmatch(r"[0-9+()\-\s]{8,15}", mobile):
            _json_response(self, 400, {"ok": False, "error": "Please enter a valid mobile number."})
            return
        ip = self.client_address[0] if self.client_address else "unknown"
        if _rate_limited(ip):
            _json_response(self, 429, {"ok": False, "error": "Too many requests. Please wait a minute and try again."})
            return
        record = {
            "id": str(uuid.uuid4()),
            "received_at": datetime.now(timezone.utc).isoformat(),
            "student_name": name,
            "mobile": mobile,
            "class": cls,
            "ip": ip,
        }
        with _leads.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
        _json_response(self, 200, {"ok": True})

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    print(f"Serving offline mirror at http://127.0.0.1:{port}/")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()

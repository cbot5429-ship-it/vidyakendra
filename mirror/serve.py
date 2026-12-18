"""Serve the offline mirror: python3 mirror/serve.py [port].

Maps /proxy?url=... to the saved external resource and preserves query strings
used by Next.js image URLs.
"""

import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

ROOT = Path(__file__).resolve().parent
MANIFEST = json.loads((ROOT / "manifest.json").read_text())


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

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    print(f"Serving offline mirror at http://127.0.0.1:{port}/")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()

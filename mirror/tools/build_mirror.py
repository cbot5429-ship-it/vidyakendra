"""Build a complete offline mirror of www.vidyakendra.com using Playwright.

No wget. No writes to the live site. No form submissions.
Requires: playwright (Python) + installed Chromium.
"""

import hashlib
import html as htmlmod
import json
import mimetypes
import re
from pathlib import Path
from urllib.parse import quote, urlparse

from playwright.sync_api import sync_playwright

LIVE = "https://www.vidyakendra.com"
HOSTS = {"www.vidyakendra.com", "vidyakendra.com"}
PAGES = ["/", "/about", "/courses", "/contact", "/video-lectures"]
PAGE_FILES = {
    "/": "index.html",
    "/about": "about.html",
    "/courses": "courses.html",
    "/contact": "contact.html",
    "/video-lectures": "video-lectures.html",
}
EXTERNAL_HOSTS = {
    "fonts.googleapis.com",
    "fonts.gstatic.com",
    "i.ytimg.com",
    "www.google.com",
    "www.youtube.com",
    "youtube.com",
    "maps.googleapis.com",
    "maps.gstatic.com",
    "maps.google.com",
    "khms0.googleapis.com",
    "khms1.googleapis.com",
    "khms2.googleapis.com",
    "khms3.googleapis.com",
    "gstatic.com",
}
ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
EXTERNAL = ROOT / "external"
ASSETS = SITE / "assets"

blobs = {}  # normalized key -> {"url", "body", "ctype"}


def norm_key(url):
    u = urlparse(url)
    if u.netloc in HOSTS:
        return (u.path or "/") + ("?" + u.query if u.query else "")
    return url.split("#")[0]


def ext_for(url, ctype):
    path = urlparse(url).path
    suffix = Path(path).suffix.lower()
    if suffix in {".js", ".css", ".html", ".pdf", ".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg", ".ico", ".woff", ".woff2", ".ttf"}:
        return suffix
    guessed = mimetypes.guess_extension((ctype or "").split(";")[0].strip()) or ""
    if guessed == ".jpe":
        guessed = ".jpg"
    return guessed or ".bin"


def record(url, body, ctype):
    key = norm_key(url)
    if key not in blobs and body is not None:
        blobs[key] = {"url": url, "body": body, "ctype": ctype or "application/octet-stream"}


EXTRACT_JS = r"""() => {
  const out = [];
  const add = (u, kind) => {
    if (!u) return;
    try { out.push([new URL(u, location.href).href, kind]); } catch (e) {}
  };
  document.querySelectorAll('a[href]').forEach(e => add(e.getAttribute('href'), 'link'));
  document.querySelectorAll('img[src]').forEach(e => add(e.getAttribute('src'), 'asset'));
  document.querySelectorAll('img[srcset]').forEach(e =>
    e.getAttribute('srcset').split(',').forEach(p => add(p.trim().split(/\s+/)[0], 'asset')));
  const pairs = [
    ['script[src]', 'src'], ['link[href]', 'href'], ['iframe[src]', 'src'],
    ['source[src]', 'src'], ['video[src]', 'src'], ['audio[src]', 'src'],
    ['embed[src]', 'src'], ['object[data]', 'data']
  ];
  pairs.forEach(([sel, attr]) => document.querySelectorAll(sel).forEach(e => add(e.getAttribute(attr), 'asset')));
  [...document.querySelectorAll('[style]')].forEach(e => {
    const m = e.getAttribute('style').match(/url\(['"]?([^'")]+)/g) || [];
    m.forEach(x => add(x.replace(/url\(['"]?/, ''), 'asset'));
  });
  [...document.querySelectorAll('body *')].forEach(e => {
    const bg = getComputedStyle(e).backgroundImage || '';
    const m = bg.match(/url\(["']?([^"')]+)/g) || [];
    m.forEach(x => add(x.replace(/url\(["']?/, ''), 'asset'));
  });
  return out;
}"""


def relevant(url, kind):
    u = urlparse(url)
    if u.scheme not in {"http", "https"}:
        return False
    if u.netloc in HOSTS:
        return True
    return kind == "asset" and u.netloc in EXTERNAL_HOSTS


def build():
    SITE.mkdir(parents=True, exist_ok=True)
    ASSETS.mkdir(parents=True, exist_ok=True)
    EXTERNAL.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        page = ctx.new_page()

        def on_response(r):
            if r.status >= 400:
                return
            try:
                body = r.body()
            except Exception:
                return
            record(r.url, body, r.headers.get("content-type"))

        page.on("response", on_response)

        discovered = set()
        for route in PAGES:
            page.goto(LIVE + route, wait_until="networkidle", timeout=60000)
            for _ in range(5):
                page.evaluate("() => window.scrollTo(0, document.body.scrollHeight)")
                page.wait_for_timeout(250)
            for url, kind in page.evaluate(EXTRACT_JS):
                if relevant(url, kind):
                    discovered.add((url, kind))
            # Force all srcset variants, including ones the browser did not choose.
            for src in page.evaluate("""() => [...document.querySelectorAll('img[srcset]')].flatMap(i => i.getAttribute('srcset').split(',').map(p => new URL(p.trim().split(/\\s+/)[0], location.href).href))"""):
                if relevant(src, "asset"):
                    discovered.add((src, "asset"))

        # PDFs and any missed internal page links.
        for url, kind in list(discovered):
            if url.lower().endswith(".pdf") or kind == "link":
                print("discovered", kind, url)

        # Download everything discovered that was not already captured.
        for url, kind in sorted(discovered):
            key = norm_key(url)
            if key in blobs:
                continue
            try:
                r = ctx.request.get(url, timeout=20000)
                if r.status < 400:
                    record(r.url, r.body(), r.headers.get("content-type"))
            except Exception as e:
                print("skip", url, str(e)[:80])

        # Google Fonts CSS references font binaries on fonts.gstatic.com.
        for key, data in list(blobs.items()):
            if "fonts.googleapis.com" in data["url"]:
                text = data["body"].decode("utf-8", "ignore")
                for u in re.findall(r"url\((https://fonts\.gstatic\.com/[^)]+)\)", text):
                    if norm_key(u) not in blobs:
                        try:
                            r = ctx.request.get(u, timeout=20000)
                            if r.status < 400:
                                record(r.url, r.body(), r.headers.get("content-type"))
                        except Exception:
                            pass
        browser.close()

    if "/" not in blobs:
        raise SystemExit("homepage HTML was not captured")

    # Write files and build manifest.
    manifest = {}
    for key, data in sorted(blobs.items()):
        is_internal = key.startswith("/")
        ext = ext_for(data["url"], data["ctype"])
        filename = hashlib.sha1(key.encode()).hexdigest()[:16] + ext
        rel = (ASSETS if is_internal else EXTERNAL).relative_to(ROOT) / filename
        (ROOT / rel).write_bytes(data["body"])
        manifest[key] = {"file": rel.as_posix(), "ctype": data["ctype"], "url": data["url"]}

    # Rewritten HTML pages use stable names.
    for path, filename in PAGE_FILES.items():
        data = blobs.get(path)
        if not data:
            print("missing page", path)
            continue
        rel = (SITE / filename).relative_to(ROOT)
        manifest[path] = {"file": rel.as_posix(), "ctype": "text/html; charset=utf-8", "url": data["url"]}
        manifest["/" + filename] = manifest[path]

    # Replacement map: internal absolute -> root-relative, external -> local proxy.
    replacements = {}
    for key in list(manifest):
        if key.startswith("/"):
            targets = [LIVE + key]
            if key != "/":
                targets.append(LIVE + key.rstrip("/"))
            for src in targets:
                replacements[src] = key
        else:
            replacements[key] = "/proxy?url=" + quote(key, safe="")

    replacements[LIVE] = "/"
    replacements["http://www.vidyakendra.com"] = "/"

    html_replacements = {}
    for src, target in replacements.items():
        if "&" in src:
            html_replacements[src.replace("&", "&amp;")] = target.replace("&", "&amp;")
            html_replacements[src.replace("&", "\\u0026")] = target.replace("&", "\\u0026")
    html_replacements.update(replacements)

    def rewrite(text, html_mode):
        table = html_replacements if html_mode else replacements
        for src in sorted(table, key=len, reverse=True):
            text = text.replace(src, table[src])
        text = text.replace("https://www.vidyakendra.com", "").replace("http://www.vidyakendra.com", "")
        return text

    # Rewrite text assets in place.
    for key, entry in manifest.items():
        ctype = entry["ctype"]
        if not ("javascript" in ctype or "css" in ctype or "html" in ctype):
            continue
        page_files = {"site/" + name for name in PAGE_FILES.values()}
        if key in PAGE_FILES or entry["file"] in page_files:
            continue
        fp = ROOT / entry["file"]
        text = fp.read_text("utf-8", "ignore")
        fp.write_text(rewrite(text, False), "utf-8")

    for path, filename in PAGE_FILES.items():
        data = blobs.get(path)
        if not data:
            continue
        text = data["body"].decode("utf-8", "ignore")
        (SITE / filename).write_text(rewrite(text, True), "utf-8")

    (ROOT / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True), "utf-8")
    print(f"mirror built: {len(manifest)} mapped resources, {sum(1 for p in ROOT.rglob('*') if p.is_file())} files")


if __name__ == "__main__":
    build()

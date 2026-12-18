# Offline mirror

Full local copy of `https://www.vidyakendra.com/` built with Playwright (not wget).

## Run

```bash
python3 mirror/serve.py 8765
# open http://127.0.0.1:8765/
```

## What is included

- All five routes: `/`, `/about`, `/courses`, `/contact`, `/video-lectures`
- Every `srcset` image variant, lazy-loaded JS/CSS chunks, PDFs, favicon
- External subresources from Google Fonts and YouTube thumbnails, rewritten to a local `/proxy` endpoint
- Rewritten links for offline browsing
- `manifest.json` maps original URLs to local files

## Files

- `site/` — rewritten HTML pages and local assets
- `external/` — captured external subresources
- `tools/build_mirror.py` — rebuild script (requires Python Playwright + Chromium)
- `serve.py` — local server that understands the manifest and `/proxy?url=...`
- `manifest.json` — URL → file map

## Limits

- Outbound social/video links (Instagram, LinkedIn, YouTube watch pages) are not mirrored; they remain external links.
- Google Maps iframe dynamic tile requests may be incomplete because they are generated at runtime; the saved iframe HTML and any captured subresources are included.
- This is a snapshot of generated output, not the Next.js source. Edits here are a local working copy only.

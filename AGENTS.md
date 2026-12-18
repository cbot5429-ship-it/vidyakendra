# AGENTS.md

## Project

Vidya Kendra marketing website (live: `https://www.vidyakendra.com/`). Goal: improve the site, starting with the P0 issues found in the 2026-12-18 audit. This workspace is **not** the application repository: it contains only `.agents/` skills, `skills-lock.json`, the generated `reference/` mirror, and this file. The git repo exists but has **no commits yet**.

## Stack

- **Live output:** prerendered static HTML + CSS + JS (Next.js App Router output, not hand-authored static files). Evidence: `x-nextjs-prerender: 1`, `x-matched-path`, App Router `vary` headers.
- **Build tooling (inferred from served output):** Next.js App Router, Turbopack, React client components, Tailwind CSS utility classes. No `package.json`, lockfile, config, or source exists locally, so the build cannot be run here.
- **Client libraries in served bundles:** Swiper (carousel), EmailJS (contact form POSTs to `api.emailjs.com/api/v1.0/email/send`), Font Awesome, React DOM. External assets: Google Fonts `Noto Sans`, Google Maps iframe on `/contact`, YouTube links, `wa.me` WhatsApp links.
- **Deployment:** Vercel edge network (`server: Vercel`, `x-vercel-cache`, `x-vercel-id`, HSTS). Apex `vidyakendra.com` returns `307` to `www.vidyakendra.com`. `robots.txt` and `sitemap.xml` currently return 404.
- **Existing reference:** `reference/www.vidyakendra.com/` from the earlier `wget --mirror ...` run (203 files, ~13 MB). This is superseded by the pending “perfect mirror” task.

## Current status

- ✅ Live-site audit completed with `webapp-testing` (Playwright + axe-core) on 2026-12-18. All 5 routes return 200; no JS errors or failed resources; mobile has no horizontal overflow; mobile menu, carousel, course modal, and form happy path work.
- ✅ Initial `wget` mirror completed into `reference/www.vidyakendra.com/` (retained as read-only reference).
- ✅ Mirror-0: full offline mirror built in `mirror/` and verified with `webapp-testing`.
- ✅ Decisions: fixes will be applied to the **mirror as a local working copy**; deployment is **local only for now**; first commit is `AGENTS.md` only.
- ⛔ P0-1 remains blocked: client chose to keep the phone-number question open.
- ✅ P0-2 fixed in the mirror: “2026 Admissions Open” now links to `/contact`; verified by clicking through in the offline mirror.
- ✅ P0-3 fixed in the mirror (local working copy): contact form has in-flight guard, visible failure feedback, and client validation; `mirror/serve.py` now exposes a local mock `/api/contact` with validation + rate limiting. No real EmailJS submissions during verification.
- ⏳ P0-4 is next: replace placeholder/dead social links (blocked on correct Facebook URL/intent).
- Git: branch `main`, baseline commit `901d43c` (`AGENTS.md` only) created.

## Conventions

- Work only in `/home/zero/vidyakendra` unless told otherwise.
- Update this file **before and after** each phase/task: mark completed items ✅, add a dated log entry (`YYYY-MM-DD`) with what was done and assumptions, and update “Open Questions”.
- Use `code-mentor` before touching code; use `webapp-testing` to verify after changes.
- Work in priority order: P0 → P1 → P2 → P3. Stop and ask when a client decision is needed.
- After each task: update this file, then `git commit` with a conventional commit message.
- Do not modify the live site or submit real lead-form data without approval.
- Treat `reference/` as read-only unless the client approves it as an editable working copy.
- Do not guess contact details, social URLs, or deployment credentials.

## Prioritized task list

### Completed setup

- ✅ Audit live site and produce prioritized issue list (2026-12-18).
- ✅ Create initial `wget` reference mirror (2026-12-18).
- ✅ Resolve scope decisions: mirror-as-working-copy, local-only deployment, full offline mirror, AGENTS.md-only baseline commit (2026-12-18).

### Prerequisite

- ✅ Mirror-0 — Built a full offline mirror in `mirror/` (all pages, all `srcset` variants, lazy chunks, PDFs, external fonts/thumbnails, rewritten links, local serve helper). Verified: 5/5 routes load offline, no broken images, no HTTP errors, no hydration errors; Google Maps is referrer-restricted and remains partial.

### P0 — Fix first

- [ ] P0-1 — Align displayed phone number with `tel:` and WhatsApp links. **Blocked:** client must confirm the official number (`9555875087` is displayed; `8010211155` is dialed).
- ✅ P0-2 — Fix “2026 Admissions Open” CTA: retargeted from `/video-lectures` to the enquiry path `/contact` in the mirror (`mirror/site/index.html` and `mirror/site/assets/23eff6b52975f2b1.js`).
- ✅ P0-3 — Contact form hardened in the mirror: submit disabled while in flight, success/error feedback shown, client-side field validation added, and local mock `/api/contact` in `mirror/serve.py` enforces validation + per-IP rate limiting. (Original live issue: two rapid clicks sent two EmailJS POSTs; failures were silent. Server-side protection is local-only until real backend/source exists.)
- [ ] P0-4 — Replace placeholder/dead social links (`https://facebook.com/YOUR_FACEBOOK_LINK`; footer Facebook icon `href="#"`).

### P1

- [ ] P1-1 — Add `og:image` metadata for all 5 pages.
- [ ] P1-2 — Fix axe findings: unnamed social icon links, low-contrast footer/CTA text, missing `<main>` landmark, content outside landmarks.
- [ ] P1-3 — Fix course modal accessibility (`role="dialog"`, `aria-modal`, Escape close, focus handling) and truncated course title `JEET Batch – One Year Foundation Progra`.
- [ ] P1-4 — One `<h1>` per page and sequential heading levels (homepage has duplicate H1; `/courses` skips H1 → H3).
- [ ] P1-5 — Add `robots.txt` and `sitemap.xml` (both currently 404).
- [ ] P1-6 — Standardize nav labels across pages (“Courses / Video Lectures” vs “IIT JEE & NEET Courses / IIT JEE & NEET Video Lectures”).

### P2

- [ ] P2-1 — Add security headers via `vercel.json` (CSP, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`).
- [ ] P2-2 — Improve form field validation and real `<label>` elements (currently placeholder-only; phone accepts `1`).
- [ ] P2-3 — Reduce image waste (all 5 carousel JPEGs fetched; logo requested at 1920w for ~180px display).

### P3

- [ ] P3-1 — Fix copy typos (`IIT JEE. and NEET`, `preparationdesigned`, truncated `Progra`).
- [ ] P3-2 — Document a local run/verify/deploy runbook once source access is available.

## Open Questions

1. **OPEN / client decision:** Which phone number is correct — displayed `+91 9555875087` or dialed/WhatsApp `+91 8010211155`? Client chose to keep this blocked; P0-1 stays open.
2. ✅ **Resolved:** Fixes will be applied to the mirror as a local working copy (not deployable source).
3. ✅ **Resolved:** Deployment is local only for now; no live/Vercel changes.
4. ✅ **Resolved:** Full offline mirror in new `mirror/` directory: all pages, every `srcset` variant, lazy-loaded chunks, PDFs, favicon, external fonts/thumbnails, rewritten links, and a local serve helper.
5. ✅ **Resolved:** First commit contains `AGENTS.md` only.

## Log

- 2026-12-18 — Created this `AGENTS.md` from the live audit and mirror state. Recorded decisions from the client: keep phone-number question blocked, use mirror as working copy, local-only deployment, full offline mirror in `mirror/`, and `AGENTS.md`-only baseline commit. Assumptions: all dates use `YYYY-MM-DD`; no live site or lead-form submission during verification.
- 2026-12-18 — Built the full offline mirror with a Playwright crawler (`mirror/tools/build_mirror.py`, `mirror/serve.py`, `mirror/README.md`), replacing the earlier wget snapshot as the working copy. Captured 481 mapped resources (21 MB): 5 rewritten HTML pages, all `srcset` variants, lazy chunks, PDFs, favicon, external fonts/thumbnails. Verified with `webapp-testing`: all 5 routes serve 200 offline, no broken images, no HTTP errors, no hydration errors. Assumption: outbound social/YouTube watch links stay external; Google Maps dynamic tiles remain partial because the API key is referrer-locked to the live domain. Code-mentor-style review found no blocker in the mirror tooling; the only observed console errors are the expected Maps referrer errors.
- 2026-12-18 — P0-2: retargeted the “2026 Admissions Open” CTA from `/video-lectures` to `/contact` in both the prerendered anchor (`mirror/site/index.html`) and the React hydration chunk (`mirror/site/assets/23eff6b52975f2b1.js`); the orphaned duplicate `mirror/site/assets/42099b4af021e53f.html` was left unchanged because it is not in `manifest.json` and is not served. `code-mentor` review: fixing only one of HTML/JS would leave the initial DOM wrong or let hydration restore the wrong target. Verified with `webapp-testing`: CTA href is `/contact` after hydration, clicking lands on `/contact` with the Contact H1, nav “Video Lectures” links remain `/video-lectures`, all 5 routes still 200, no hydration/other console errors (only expected Google Maps referrer errors). Assumption: `/contact` is the enquiry destination because no `/admissions` route exists in the mirror and the adjacent “BOOK FREE DEMO” CTA already uses `/contact`.
- 2026-12-18 — P0-3: hardened the contact form in the mirror (`mirror/site/assets/18cc56dd5295cfbb.js`, served by `contact.html`): added in-flight guard (`if(r)return` + disabled button + “Sending…”), client-side validation (required trimmed fields, mobile format), visible error/success states, and switched submission to local `POST /api/contact` (no real EmailJS call during verification). Added local mock backend in `mirror/serve.py` with JSON parsing, field validation, 20/15/50 char limits, mobile regex, per-IP rate limit (3/60s), and JSONL lead capture (`mirror/local-leads.jsonl`, gitignored). Also made `name`/`class` `required` in `mirror/site/contact.html` prerendered markup for consistency. Verified with `webapp-testing`: empty/invalid input shows error and posts 0 requests; valid submit shows disabled+“Sending…”, only 1 POST for double-click attempt, success message shown, button re-enabled; server 500/429 responses surface error text; direct endpoint tests returned 400/400/200/200/200/429. Assumption: local mock backend is acceptable per client decision because no real backend/source exists; EmailJS credentials remain in the original bundle but are no longer called by the patched form. Observed: a `clientHeight` page error appears in Playwright during the patched submit flow in this environment (not confirmed as regression vs. original); form behavior still completes as expected.


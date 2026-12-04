# Red team daily, 2026-12-04 (short: master unchanged)

## Instructions I ran under
Daily routine message (DATE 2026-12-04; shortcut applies when master is unchanged: probe one not-checked area, keep short; local only; push to `routine/2026-12-04-red-team`, never master; final reply = this report). Standing rules win: no production, no /system/*, no secrets, additive only, stop after delivery. GitHub state read with `git ls-remote` only. This session moved to a new container: my earlier Python venv and scratch files were gone, so this run is a source read of origin/master, no probe was run.

## Headline: **GREEN-ish (one low finding), overall AMBER carried (PC1/PC1b open)**. Master is unchanged; the emailed unlock-token page carries no `noindex`.

Master: `f3c8227121fbec1d4c3860c63b4a383a4656f975` (same as 2026-11-24 to 12-03). Newest PR still #468; none opened or merged since.

## What I did
Took "whether `/unlock` pages are `noindex`" from yesterday's not-checked list. Read `base.html`, `unlock_confirm.html`, `auth.py` (`_unlock_invalid_page`, `/unlock/{token}`), `public.py` (`robots.txt`, `sitemap.xml`) and the security-header middleware on origin/master. No evidence file (nothing was executed).

## Findings
- **Unlock page is indexable (CONFIRMED by reading, low):** `base.html` emits `<meta name="robots" content="noindex, nofollow">` only when `session` is set. `/unlock/{token}` renders with `session=None`, so the page (valid or invalid) has no robots meta, and `robots.txt` does not disallow `/unlock`. The page also carries `rel=canonical` and `og:url` built from the request path, so the token appears in the canonical URL. The unlock token is single-use and valid for 30 minutes, and GET never consumes it (documented), so exposure is limited to a crawler or mail scanner that fetches the emailed link; the page is not in the sitemap. Held idea: add `noindex, nofollow` (a `robots` block override like `login.html` has) to `unlock_confirm.html` and the invalid-token page, and omit the canonical/`og:url` there.
- **Referer leakage (REFUTED):** responses carry `Referrer-Policy: strict-origin-when-cross-origin`, so a cross-origin request from the unlock page sends only the origin, not the token path.
- **Other token pages (not checked):** I found only `/unlock/{token}` with the token in the path; email-verification and setup links were not reviewed.

## BLOCKED / not checked
- Runtime confirmation of the headers (venv lost with the container; source read only). Rebuilding it was out of scope for a short run.
- Production proxy and uvicorn request-size limits; a real proxy chain; real UAE PASS responses.
- The `/system/grant-trial` route over HTTP (standing rule); Stripe live-mode paths.
- PC1/PC1b still open (see 2026-11-23).

## Files / commit
`reports/daily/2026-12-04/red-team.md` only. Branch `routine/2026-12-04-red-team` (built on the 2026-12-03 branch; no application code touched). Commit SHA: see final reply.

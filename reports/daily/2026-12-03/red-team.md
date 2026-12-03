# Red team daily, 2026-12-03 (short: master unchanged)

## Instructions I ran under
Daily routine message (DATE 2026-12-03; shortcut applies when master is unchanged: probe one not-checked area, keep short; local only; push to `routine/2026-12-03-red-team`, never master; final reply = this report). Standing rules win: no production, no /system/*, no secrets, additive only, stop after delivery. GitHub state read with `git ls-remote` only.

## Headline: **GREEN for this area, overall AMBER carried (PC1/PC1b open)**. Oversize query strings, cookies and paths up to 10 MB are handled without a crash or slowdown; the only reflection of input is HTML-escaped.

Master: `f3c8227121fbec1d4c3860c63b4a383a4656f975` (same as 2026-11-24 to 12-02). Newest PR still #468; none opened or merged since.

## What I did
Took "oversize `state`/`code` values" from the not-checked list (blocked on 2026-11-29 and 12-01 because the test client refuses URLs over 64 KB). `repro_redteam/probe_oversize_query.py` calls the ASGI app directly with hand-built scopes (run against a worktree of origin/master, token exchange stubbed): 100 KB, 1 MB and 10 MB values in the UAE PASS operator and customer callbacks, `/login?next=`, a session cookie, and the `/unlock/{token}` path; plus 50,000 repeated query params, NUL and invalid UTF-8, and a 100,000-slash path; then a health request. Evidence: `evidence/probe_oversize_query_on_f3c8227.txt`.

## Findings
- **Crash or stall on oversize input (REFUTED):** every case returns a normal status (303, 200 or 404) in under 180 ms, and `GET /login` is healthy afterwards.
- **Reflection (REFUTED as XSS):** `/login?next=` and the UAE PASS callbacks do not echo the input. `/unlock/{token}` echoes the path into `<link rel=canonical>` and `og:url`, HTML-escaped (`TOK<b>"x` came out as `TOK&lt;b&gt;%22x`), so no markup injection.
- **Size amplification (CONFIRMED, informational):** the unlock page reflects the path twice, so a 1 MB path gives a 2 MB response (10 MB gives 20 MB). The application sets no limit of its own. In production the proxy and server header limits (not tested here) would cap the URL long before this matters.
- **Token in canonical URL (informational):** for a live unlock token the canonical and `og:url` carry the token. Same URL the user already holds; I did not check whether the page is marked `noindex`.

## BLOCKED / not checked
- Production proxy and uvicorn request-size limits (needs the real topology); whether `/unlock` pages are `noindex`.
- A real proxy chain; real UAE PASS responses.
- The `/system/grant-trial` route over HTTP (standing rule); Stripe live-mode paths.
- PC1/PC1b still open (see 2026-11-23).

## Files / commit
`repro_redteam/probe_oversize_query.py`, `reports/daily/2026-12-03/`. Branch `routine/2026-12-03-red-team` (built on the 2026-12-02 branch; no application code touched). Commit SHA: see final reply.

# Red team daily, 2026-12-11 (short: master unchanged)

## Instructions I ran under
Daily routine message (DATE 2026-12-11; shortcut applies when master is unchanged: probe one not-checked area, keep short; local only; push to `routine/2026-12-11-red-team`, never master; final reply = this report). Standing rules win: no production, no /system/*, no secrets, additive only, stop after delivery. GitHub state read with `git ls-remote` only. Ran against a throwaway worktree of origin/master (removed afterwards).

## Headline: **AMBER (low)**. Master is unchanged; the 2026-12-04 finding is now confirmed at runtime: the unlock, email-verification and setup pages carry no indexing control, and the unlock page puts its token in the canonical URL.

Master: `f3c8227121fbec1d4c3860c63b4a383a4656f975` (same as 2026-11-24 to 12-10). Newest PR still #468; none opened or merged since.

## What I did
`repro_redteam/probe_noindex_token_pages.py` (TestClient, scratch DB) fetched the anonymous token and account pages and printed `X-Robots-Tag`, `<meta name="robots">` and the canonical link, then `robots.txt`. Evidence: `evidence/probe_noindex_token_pages_on_f3c8227.txt`.

## Findings
- **No indexing control on token pages (CONFIRMED at runtime, low):** `/unlock/{token}`, `/verify-email?token=` and `/setup?token=` return no `X-Robots-Tag` and no robots meta, while `/login` and `/register-organization` have `noindex, nofollow`. `robots.txt` disallows only signed-in areas, not these routes.
- **Token in canonical URL (CONFIRMED, informational):** `/unlock/{token}` renders `<link rel="canonical" href="https://groaml.grovisor.ae/unlock/<token>">` even for an invalid token; for `/verify-email` and `/setup` the canonical drops the query, so those tokens are not copied. A live unlock page was not separately confirmed (my seeded token may not have been accepted), but the template is the same for valid and invalid.
- **Impact:** the unlock token is single-use, valid 30 minutes, and the page is not in the sitemap, so the practical risk is a crawler or scanner that already holds the emailed link. Held idea: add a `robots` block with `noindex, nofollow` to the unlock, verify-email and setup templates and skip the canonical for them (same fix style as `login.html`).

## BLOCKED / not checked
- Whether any crawler ever reaches these URLs (needs the links to leak first).
- A real proxy chain; real UAE PASS responses; real Stripe live-mode behaviour.
- The `/system/grant-trial` route over HTTP (standing rule).
- PC1/PC1b, VE1 and BO1 still open (see 2026-11-23, 2026-12-10, 2026-12-09).

## Files / commit
`repro_redteam/probe_noindex_token_pages.py`, `reports/daily/2026-12-11/`. Branch `routine/2026-12-11-red-team` (built on the 2026-12-10 branch; no application code touched). Commit SHA: see final reply.

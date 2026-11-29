# Red team daily, 2026-11-29 (short: master unchanged)

## Instructions I ran under
Daily routine message (DATE 2026-11-29; shortcut applies when master is unchanged: probe one not-checked area, keep short; local only; push to `routine/2026-11-29-red-team`, never master; final reply = this report). Standing rules win: no production, no /system/*, no secrets, additive only, stop after delivery. UAE PASS credentials used were the published `sandbox_stage` dummies and the token exchange was stubbed, so no network call to UAE PASS was made.

## Headline: **GREEN for this area, overall AMBER carried (PC1/PC1b open)**. The operator SSO callback refuses every bad state (missing, mismatched, unknown, replayed, expired) before any token exchange and mints no session.

Master: `f3c8227121fbec1d4c3860c63b4a383a4656f975` (same as 2026-11-24 to 11-28). Newest PR still #468; none opened or merged since.

## What I did
Took "UAE PASS callback" from the carried not-checked list. `repro_redteam/probe_uaepass_callback.py` (TestClient on a scratch DB, run against a worktree of origin/master; `uaepass.exchange_code` stubbed to raise) drove `/auth/uaepass/start` and `/auth/uaepass/callback` through 13 cases. Evidence: `evidence/probe_uaepass_callback_on_f3c8227.txt`. My first run had a wrong exception name in the stub (it showed a 500 that was my stub's error, not the app) and a wrong column name; both fixed, the saved output is the corrected rerun.

## Findings
- **State binding (REFUTED as a weakness):** no cookie, cookie != state, cookie == state but unknown to the DB, empty state and no params all redirect to `/login` without calling the exchange.
- **Replay and expiry (REFUTED):** a valid state is used once (exchange called once); replaying it redirects to `/login` and the exchange count stays at 1. A state set past its `expires_at` is refused with no exchange.
- **Odd inputs (REFUTED):** CRLF and unicode in `state`, and an `error=access_denied` from the IdP, redirect to `/login` with no session cookie and no 500. Sessions minted across the whole run: 0.
- **Customer-flow callback without a session (REFUTED):** `GET /customers/1/uaepass/callback` anonymously redirects to `/login`.
- **Inert when credentials are unset (REFUTED):** `/auth/uaepass/start` and `/callback` return 404, as documented.

## BLOCKED / not checked
- 1 MB `state` and `code` values: the test client refused to build the URL (`InvalidURL`), so server handling of an oversize query was not exercised.
- A full successful SSO login and account-linking (needs a real or faked token response; the SOP2/SOP3 email-link rule was not exercised end to end); the customer-flow callback with a signed-in session; the rate limit on both route pairs.
- The `/system/grant-trial` route over HTTP (standing rule); Stripe live-mode paths.

## Files / commit
`repro_redteam/probe_uaepass_callback.py`, `reports/daily/2026-11-29/`. Branch `routine/2026-11-29-red-team` (built on the 2026-11-28 branch; no application code touched). Commit SHA: see final reply.

# Red team daily, 2026-12-01 (short: master unchanged)

## Instructions I ran under
Daily routine message (DATE 2026-12-01; shortcut applies when master is unchanged: probe one not-checked area, keep short; local only; push to `routine/2026-12-01-red-team`, never master; final reply = this report). Standing rules win: no production, no /system/*, no secrets, additive only, stop after delivery. GitHub access note: the built-in GitHub MCP tools were retired for this session; I used `git ls-remote` only, no GitHub API calls.

## Headline: **GREEN for this area, overall AMBER carried (PC1/PC1b open)**. The documented 10/minute per-IP limit holds on all four UAE PASS routes; the one bypass I saw is the already-known A2 case (spoofed header with no proxy-appended hop).

Master: `f3c8227121fbec1d4c3860c63b4a383a4656f975` (same as 2026-11-24 to 11-30). Newest PR still #468; none opened or merged since.

## What I did
Took "rate limit on both UAE PASS route pairs" from the not-checked list. `repro_redteam/probe_uaepass_ratelimit.py` (TestClient, scratch DB, run against a worktree of origin/master, token exchange stubbed) sent 14 requests to each of `/auth/uaepass/start`, `/auth/uaepass/callback`, `/customers/1/uaepass/start`, `/customers/1/uaepass/callback`, then 14 callback requests with a rotating `X-Forwarded-For`, with proxy trust off and on. Evidence: `evidence/probe_uaepass_ratelimit_on_f3c8227.txt`.

## Findings
- **Per-IP limit (REFUTED as a weakness):** all four routes return 303 for requests 1-10 and 429 from request 11, as documented.
- **Spoofing with proxy trust off (REFUTED):** rotating `X-Forwarded-For` is ignored; 429 still starts at request 11.
- **Spoofing with `AMLKIT_BEHIND_PROXY=1` (CONFIRMED, known, informational):** with a single, client-supplied `X-Forwarded-For` hop (no proxy-appended hop to its right), 14 of 14 requests pass. This is finding A2 from 2026-10-11, not new. `client_ip` reads the header right to left and takes the first public hop; Cloud Run appends the real client address, so production traffic should not reach the app without that hop. I did not test a real proxy chain. Note I set the env var at runtime, which works here because `client_ip` reads it per request.

## BLOCKED / not checked
- A real proxy chain (needs the production topology); oversize `state`/`code` values (client library refuses the URL); the operator-SSO account-linking rule (SOP2/SOP3 email match) end to end.
- The `/system/grant-trial` route over HTTP (standing rule); Stripe live-mode paths.
- PC1/PC1b still open (see 2026-11-23).

## Files / commit
`repro_redteam/probe_uaepass_ratelimit.py`, `reports/daily/2026-12-01/`. Branch `routine/2026-12-01-red-team` (built on the 2026-11-30 branch; no application code touched). Commit SHA: see final reply.

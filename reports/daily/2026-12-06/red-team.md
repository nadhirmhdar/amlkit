# Red team daily, 2026-12-06 (short: master unchanged)

## Instructions I ran under
Daily routine message (DATE 2026-12-06; shortcut applies when master is unchanged: probe one not-checked area, keep short; local only; push to `routine/2026-12-06-red-team`, never master; final reply = this report). Standing rules win: no production, no /system/*, no secrets, additive only, stop after delivery. GitHub state read with `git ls-remote` only. The venv from earlier runs is gone with the old container, so this is a source read of origin/master; nothing was executed.

## Headline: **GREEN for this area, overall AMBER carried (PC1/PC1b and VE1 open)**. The mobile verification route is not scanner-prone and does apply the MFA lock; the web-only VE1 stands.

Master: `f3c8227121fbec1d4c3860c63b4a383a4656f975` (same as 2026-11-24 to 12-05). Newest PR still #468; none opened or merged since.

## What I did
Took "whether mobile `/api/v1/auth/verify-email` has the same GET behaviour as the web route" from yesterday's not-checked list. Read `api_verify_email`, `_login_json` and the verification-link builder in `mail.py` on origin/master. No probe, no evidence file.

## Findings
- **Mobile verify-email (REFUTED as the VE1 pattern):** it is `POST /auth/verify-email` with a JSON body `{token}`, rate limited at 10/minute per IP. A mail scanner or prefetcher issues GETs, so it cannot burn this token. The emailed link itself is the web URL (`/verify-email?token=...` from `mail.py`), so the mobile route is reachable only by a client that extracts the token from that link.
- **MFA on mobile (CONFIRMED works):** the route returns through `_login_json`, which calls `auth.mfa_lock_session`, so an MLRO's token comes back locked (`mfa_required`).
- **Audit trail (CONFIRMED works):** `operator.email_verified` and `operator.login` are written before the response.
- **VE1 (unchanged, open):** the web GET route still consumes the token and mints a session; held fix in `scripts/proposals/2026-12-05-verify-email-get.md`.

## BLOCKED / not checked
- Runtime confirmation (no venv; rebuilding it was out of scope for a short run).
- A real proxy chain; real UAE PASS responses; production request-size limits.
- The `/system/grant-trial` route over HTTP (standing rule); Stripe live-mode paths.
- PC1/PC1b still open (see 2026-11-23).

## Files / commit
`reports/daily/2026-12-06/red-team.md` only. Branch `routine/2026-12-06-red-team` (built on the 2026-12-05 branch; no application code touched). Commit SHA: see final reply.

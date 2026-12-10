# Red team daily, 2026-12-10 (short: master unchanged)

## Instructions I ran under
Daily routine message (DATE 2026-12-10; shortcut applies when master is unchanged: probe one not-checked area, keep short; local only; push to `routine/2026-12-10-red-team`, never master; final reply = this report). Standing rules win: no production, no /system/*, no secrets, additive only, stop after delivery. GitHub state read with `git ls-remote` only. I ran against a throwaway worktree of origin/master (removed afterwards) with the venv rebuilt on 2026-12-09.

## Headline: **AMBER**. Master is unchanged; VE1 is now reproduced at runtime: a plain GET of the emailed verification link verifies the account, burns the token and returns a working session to whoever fetched it.

Master: `f3c8227121fbec1d4c3860c63b4a383a4656f975` (same as 2026-11-24 to 12-09). Newest PR still #468; none opened or merged since.

## What I did
Upgraded VE1 (2026-12-05, source read) to a runtime check. `repro_redteam/probe_verify_email_get.py` (TestClient, scratch DB): two unverified operators in one org, an analyst and an MLRO, each with a token from `create_email_verify_token`. A "scanner" client issues a plain GET of `/verify-email?token=...`, then requests `/customers`; a second "user" client then clicks the same link. Evidence: `evidence/probe_verify_email_get_on_f3c8227.txt`.

## Findings
- **VE1 (CONFIRMED at runtime, low-medium):**
  - **Analyst:** the scanner's GET returns 303 to `/` with a session cookie; one session is minted with `mfa_verified=1`, `email_verified_at` is set, and the scanner's next request to `/customers` returns 200. The real user's click then shows "invalid, expired, or already used".
  - **MLRO:** the same GET returns 303 to `/mfa/setup`, the minted session has `mfa_verified=0`, and `/customers` redirects to `/login`, so the MFA lock holds; the real user still finds the link used up.
  - Effects: any prefetcher or mail scanner burns the link (usability, forcing a resend), and for non-MLRO roles it receives a usable session, which is the same trust as holding the link but a larger hand-off than the read-only GET on `/unlock/{token}`.
  - Held fix: `scripts/proposals/2026-12-05-verify-email-get.md` (GET shows a confirm page, CSRF-protected POST redeems).
- **MFA gate (CONFIRMED works for MLRO):** the lock applies on this path as documented.

## BLOCKED / not checked
- Whether real mail scanners fetch the link (depends on recipients' mail systems; not testable locally).
- A real proxy chain; real UAE PASS responses; real Stripe live-mode behaviour.
- The `/system/grant-trial` route over HTTP (standing rule).
- PC1/PC1b and BO1 still open (see 2026-11-23, 2026-12-09).

## Files / commit
`repro_redteam/probe_verify_email_get.py`, `reports/daily/2026-12-10/`. Branch `routine/2026-12-10-red-team` (built on the 2026-12-09 branch; no application code touched). Commit SHA: see final reply.

# Red team daily, 2026-12-05 (short: master unchanged)

## Instructions I ran under
Daily routine message (DATE 2026-12-05; shortcut applies when master is unchanged: probe one not-checked area, keep short; local only; push to `routine/2026-12-05-red-team`, never master; final reply = this report). Standing rules win: no production, no /system/*, no secrets, additive only, stop after delivery. GitHub state read with `git ls-remote` only. The venv from earlier runs is gone with the old container, so this is again a source read of origin/master, nothing was executed.

## Headline: **AMBER (one new low finding)**. Master is unchanged; `GET /verify-email` uses up the verification token and logs in whoever fetches it, so a mail link scanner can burn it.

Master: `f3c8227121fbec1d4c3860c63b4a383a4656f975` (same as 2026-11-24 to 12-04). Newest PR still #468; none opened or merged since.

## What I did
Followed up yesterday's "other token pages not reviewed". Listed routes carrying a token in the path (`/unlock/{token}` only) or query (`/setup`, `/verify-email`) and read `setup_form` and `verify_email` in `amlkit/api/routers/auth.py` on origin/master. No probe, no evidence file.

## Findings
- **VE1 (CONFIRMED by reading, low-medium): GET with side effects on the email-verification link.** `GET /verify-email?token=` calls `consume_email_verify_token`, writes the `operator.email_verified` and `operator.login` audit rows, creates a session and sets the cookie, all on a plain GET. Two consequences:
  - A mail-security scanner or link prefetcher that opens the emailed link uses the token up; the real user then sees "invalid, expired, or already used" and must request a resend.
  - The session cookie goes to the fetcher, not the user. For an MLRO it stays MFA-locked (`mfa_lock_session`); for a non-MLRO role it would be a usable session for whoever fetched the link. That is no worse than link possession, which is the design, but it is a larger hand-off than `/unlock/{token}`, which was deliberately made read-only on GET (CR-30). Held fix: VE1 in `scripts/proposals/2026-12-05-verify-email-get.md`.
  - Same pattern noted for the unlock link on 2026-11-02 was fixed upstream; this one was not reported before.
- **`/setup?token=` GET (REFUTED):** read-only; the token is consumed only by the POST, and an invalid token gives one generic message.
- **Indexing and canonical (REFUTED for query tokens):** the canonical URL uses `request.url.path`, so `?token=` is not copied into `rel=canonical`/`og:url` for `/setup` and `/verify-email`. They still lack `noindex` (same gap as the unlock page, 2026-12-04).

## BLOCKED / not checked
- Runtime confirmation (no venv); whether mobile `/api/v1/auth/verify-email` has the same GET behaviour (it is a JSON API, 2026-10-17 covered rate limits only).
- A real proxy chain; real UAE PASS responses; production request-size limits.
- The `/system/grant-trial` route over HTTP (standing rule); Stripe live-mode paths.
- PC1/PC1b still open (see 2026-11-23).

## Files / commit
`reports/daily/2026-12-05/red-team.md`, `scripts/proposals/2026-12-05-verify-email-get.md`. Branch `routine/2026-12-05-red-team` (built on the 2026-12-04 branch; no application code touched). Commit SHA: see final reply.

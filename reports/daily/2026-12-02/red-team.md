# Red team daily, 2026-12-02 (short: master unchanged)

## Instructions I ran under
Daily routine message (DATE 2026-12-02; shortcut applies when master is unchanged: probe one not-checked area, keep short; local only; push to `routine/2026-12-02-red-team`, never master; final reply = this report). Standing rules win: no production, no /system/*, no secrets, additive only, stop after delivery. UAE PASS credentials were the published `sandbox_stage` dummies; the token exchange and userinfo were stubbed (no network). I used `git ls-remote` only for GitHub state.

## Headline: **GREEN for this area, overall AMBER carried (PC1/PC1b open)**. The operator SSO linking policy behaves exactly as documented: weak assurance, unverified or inactive operators, locked accounts and uuid hijack attempts are all refused, and an MLRO who signs in by SSO still lands on MFA.

Master: `f3c8227121fbec1d4c3860c63b4a383a4656f975` (same as 2026-11-24 to 12-01). Newest PR still #468; none opened or merged since.

## What I did
Took "operator-SSO account-linking rule (SOP2/SOP3 email match) end to end" from the not-checked list. `repro_redteam/probe_uaepass_linking.py` (TestClient, scratch DB, run against a worktree of origin/master, exchange and userinfo stubbed) drove `/auth/uaepass/callback` for 14 profile and operator combinations on a org with an MLRO plus five other operators. Evidence: `evidence/probe_uaepass_linking_on_f3c8227.txt`. I also read `auth.resolve_uaepass_operator`.

## Findings
- **Assurance gate (REFUTED as a weakness):** SOP1 and a missing `userType` with a matching verified email do not link (redirect `/login`, no session, uuid stays NULL). SOP2 links and mints one session; the uuid is stored.
- **Operator state (REFUTED):** an unverified-email operator and an inactive operator are not linked at SOP3. An email with different case and padding links to the right operator.
- **Identity hijack (REFUTED):** an already-linked operator is not re-linked to a different uuid (still `uuid-linked`); a profile with no uuid, or no email and an unknown uuid, is refused.
- **Locked account (REFUTED):** a password-locked operator (`locked_until` in the future) is refused by SSO and audited as `operator.sso_refused_locked`.
- **MFA (CONFIRMED works):** an MLRO linked by SSO gets a session with `mfa_verified=0` and a redirect to `/mfa/setup`; the audit log holds `operator.login` rows for the successful sign-ins.
- **By design, informational:** once a uuid is stored, later sign-ins match on uuid alone and ignore assurance level (a SOP1 profile with the stored uuid signs in). The assurance gate applies only to the first email-based link, as documented. The risk is only that a user later downgraded to SOP1 by UAE PASS still signs in; it follows the stored identity, not the email claim.
- **Locked MLRO session (informational):** `GET /customers` with that unverified session redirects to `/login` rather than `/mfa/setup`; access is denied either way.

## BLOCKED / not checked
- A real UAE PASS response (needs real or staging credentials); SOP2 users whose email UAE PASS has not itself verified (a trust decision in the policy, not testable locally).
- A real proxy chain; oversize `state`/`code` values.
- The `/system/grant-trial` route over HTTP (standing rule); Stripe live-mode paths.
- PC1/PC1b still open (see 2026-11-23).

## Files / commit
`repro_redteam/probe_uaepass_linking.py`, `reports/daily/2026-12-02/`. Branch `routine/2026-12-02-red-team` (built on the 2026-12-01 branch; no application code touched). Commit SHA: see final reply.

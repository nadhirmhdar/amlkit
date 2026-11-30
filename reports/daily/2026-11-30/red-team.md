# Red team daily, 2026-11-30 (short: master unchanged)

## Instructions I ran under
Daily routine message (DATE 2026-11-30; shortcut applies when master is unchanged: probe one not-checked area, keep short; local only; push to `routine/2026-11-30-red-team`, never master; final reply = this report). Standing rules win: no production, no /system/*, no secrets, additive only, stop after delivery. UAE PASS credentials were the published `sandbox_stage` dummies and the token exchange and userinfo were stubbed, so no network call was made.

## Headline: **GREEN for this area, overall AMBER carried (PC1/PC1b open)**. The customer-verification UAE PASS flow keeps tenants apart: another org's customer cannot be started, verified or written to, and a state cannot be replayed or reused across purposes.

Master: `f3c8227121fbec1d4c3860c63b4a383a4656f975` (same as 2026-11-24 to 11-29). Newest PR still #468; none opened or merged since.

## What I did
Took "customer-flow callback with a signed-in session" from yesterday's not-checked list. `repro_redteam/probe_uaepass_customer_tenant.py` (TestClient, scratch DB, run against a worktree of origin/master): two orgs from `grant_trial`, one customer each (inserted directly, because `onboard` refuses without fresh sanctions datasets in a scratch DB), sessions minted with `auth.create_session`, `exchange_code` and `fetch_userinfo` stubbed. Evidence: `evidence/probe_uaepass_customer_tenant_on_f3c8227.txt`. My first runs failed on my own scratch setup (missing NOT NULL columns, then a stub returning a dict instead of a parsed profile, which showed as a 500 on the control case); both fixed, the saved output is the corrected rerun.

## Findings
- **Cross-tenant start (REFUTED):** an Alpha operator starting Bravo's customer, or customer 99999, is redirected to `/customers` and no `uaepass_states` row is created; anonymous start goes to `/login`.
- **Cross-tenant callback (REFUTED):** Bravo replaying Alpha's state on Bravo's customer, and Alpha using its own valid state against Bravo's customer id, both redirect with zero exchange calls and zero verification rows written for Bravo.
- **Control (CONFIRMED works):** Alpha on its own customer writes exactly one `uaepass_verifications` row with Alpha's `org_id`.
- **Replay (REFUTED):** replaying the consumed state redirects and the verification count stays at 1.
- **Purpose confusion (REFUTED):** an `operator_sso` state sent to the customer callback writes nothing.

## BLOCKED / not checked
- The rate limit on both UAE PASS route pairs; oversize `state`/`code` values (client library refuses to build the URL); the operator-SSO account-linking rule (SOP2/SOP3 email match) end to end.
- The `/system/grant-trial` route over HTTP (standing rule); Stripe live-mode paths.
- PC1/PC1b still open (see 2026-11-23).

## Files / commit
`repro_redteam/probe_uaepass_customer_tenant.py`, `reports/daily/2026-11-30/`. Branch `routine/2026-11-30-red-team` (built on the 2026-11-29 branch; no application code touched). Commit SHA: see final reply.

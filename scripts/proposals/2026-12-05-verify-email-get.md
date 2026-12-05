# 2026-12-05 HELD proposal (not applied; no application code edited)
## VE1: `GET /verify-email?token=` consumes the token and mints a session
Mirror the `/unlock/{token}` pattern (CR-30): GET renders a confirmation page that does not consume the token; a CSRF-protected POST redeems it, audits `operator.email_verified`, creates the session and applies `mfa_lock_session`. Add `noindex, nofollow` to that page. Keep the existing audit rows and the self-serve `operator_org_pending` redirect on the POST path. Existing emailed links keep working (GET still shows a page with a button).

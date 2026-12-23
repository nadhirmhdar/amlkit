# mlro-user report, 2026-12-23

**Headline: GREEN.** master is unchanged. The mobile sign-in holds up: an MLRO token is useless until TOTP is verified, wrong codes lock out, logout revokes only that token, and login errors reveal nothing about the account.

## Instructions I ran under
Routine "groAML daily: mlro-user". Local seeded instance only. No production, no /system/*, no secrets, additive-only. Report goes to branch `routine/2026-12-23-mlro-user`, never master. After delivery I stop: no polling, no CI re-checks, no reminders.

## Base
origin/master = `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged since 11-25. Highest PR ref still 468. Shortcut applied: one new workflow, mobile sign-in, MFA lock and logout (`mob23`, log in `mlro-user-evidence/log_mob23.json`).

## What I did
Signed in on the mobile API as the MLRO and the officer, probed a locked token, entered wrong codes, logged out, and compared error messages.

| Step | Result |
|---|---|
| Wrong password for the real MLRO, an unknown email, wrong password for the real officer | all three: 401 "Incorrect email or password." (no account enumeration) |
| MLRO login with the right password | 200, token with `mfa_required: true`, `mfa_enrolled: true` |
| That token on customers, alerts, customers.csv, audit, admin, me | all 403 `mfa_required` |
| Seven wrong TOTP codes | four 401s, then 429 from the fifth miss on |
| Correct code after lockout | 429, "locked for 15 minutes" |
| MFA audit rows | `mfa.enrolled` 1, `mfa.failed` 5, `mfa.locked` 1 |
| Officer reads customers with no MFA | 200 (by design, MFA is MLRO-only) |
| Logout of token 1 | 200; token 1 then 401, a second token for the same officer still 200 |
| Session lifetime | 14 days from sign-in |

My driver turns off the HTTP rate limiter, so the 429 here comes from the MFA miss counter in the application, not from the limiter.

## Findings
- **MB3, REFUTED.** A password alone gets an MLRO nothing on mobile: every data route, including CSV and audit, is closed until TOTP passes.
- **MB4, REFUTED.** Login errors are identical for real and unknown accounts. The MFA lockout is audited.
- **MB5, REFUTED.** Logout revokes only the presented token, and the other session stays valid, which is what an MLRO with a phone and a tablet needs.
- **MB6, CONFIRMED, low.** A session lasts 14 days, including for an MLRO whose token was MFA-verified once. For a compliance system with sanctions and STR data, a shorter idle limit on mobile, or a periodic re-prompt for MFA, would be easier to defend. (I did not test whether idle time shortens it; `last_active` exists in the schema.)
- **MB7, CONFIRMED, low (design trade-off).** Five wrong codes lock the MLRO's MFA challenge for 15 minutes for everyone, including the real MLRO. Someone with the MLRO's password can therefore block the MLRO from signing in. The cost is a bounded 15-minute denial, against guessing codes; noted, not recommending a change.
- **MB8, CONFIRMED, low.** The lock message says "locked for 15 minutes" but nothing tells the MLRO's colleagues or the other MLRO that a lockout happened; only the audit row records it.

## Still open, most important first
- High: RK1, RK2, TH1, TH4, FZ1, NT1.
- Medium: RA1, KY1, KY2, KY4, SG1, SG2, DC1, DC2, ED3, CAL1–CAL3, PO1, CH1, FZ2, MB1, AI1, AI2, LV1, TH2, TH3.
- The long standing list from earlier reports (not re-verified today).

## BLOCKED / not checked
- Real HTTP rate limits on login and MFA (driver disables the limiter).
- Backup codes and the 30-day "remember this device" cookie (web only).
- Token behaviour after an idle period (needs real time to pass).
- goAML XSD validation, adverse media (GDELT), tesseract OCR, SMTP, HSTS and payment sign-up. `/system/*` and production: not touched.

## Files
`reports/daily/2026-12-23/mlro-user.md`, `mlro_user_drive.py`, `mlro-user-evidence/`.

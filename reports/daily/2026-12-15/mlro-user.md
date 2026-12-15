# mlro-user report, 2026-12-15

**Headline: AMBER.** master is unchanged. Reactivating a former officer works and is audited, but it silently restores their old password and old assignments, with no forced password reset.

## Instructions I ran under
Routine "groAML daily: mlro-user". Local seeded instance only. No production access, no /system/* calls, no secrets, additive-only. The report goes to branch `routine/2026-12-15-mlro-user`, never master. After delivery I stop completely: no polling, CI re-checks or self-scheduled reminders.

## Base
origin/master = `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged since 11-25. Highest PR ref is still 468. Shortcut applied: one workflow, reactivation of a leaver, listed as not checked in yesterday's report.

## What I did (driver mode `react15`; evidence in `mlro-user-evidence/log_react15.json`)
Officer Omar logged in, was assigned an alert, was deactivated by the MLRO, tried to log in, and was then reactivated.

| Step | Result |
|---|---|
| Deactivated Omar logs in | stays on the login page; no account-specific message |
| MLRO reactivates | "Operator reactivated." |
| Omar logs in with his **old password** | succeeds (303 to `/`) |
| Session from before the deactivation | still dead (redirects to /login) |
| Forced password change after reactivation | no such flag in the schema |
| Alert assigned to Omar earlier | shows him as assignee again |
| Audit | `operator.deactivate` and `operator.reactivate` rows |
| Officer tries to deactivate someone | 403 |

## Findings
- **RA1, CONFIRMED, medium.** Reactivation only flips the active flag. The leaver's old password works again, and nothing asks for a new one. A person who left, possibly on bad terms, or whose password was shared or leaked while they were away, is back with the same credential. Officers are not challenged for MFA, so the password is all there is. Suggested fix: reactivation issues a one-time reset link or forces a password change at next login.
- **RA2, CONFIRMED, low.** The MLRO is not shown what the person will get back (assigned alerts, pending proposals) when they click Reactivate, and the audit row carries no detail (`None`), so it does not say who reactivated whom beyond the object id.
- **RA3, REFUTED as a defect.** Old sessions stay revoked, only an MLRO can reactivate, the operator limit check applies, and a deactivated login shows no account-specific hint.

## Still open and most important
**FZ1 (high, 12-11/12-12), NT1 (high, 12-05).** Then ED3, CAL1–CAL3, PO1, CH1, FZ2, MB1, AI1, AI2, LV1.

Others, not re-verified today: UBO1b, QU1/QU2, EX1–EX3, CL1/CL2, TX1–TX3, SO1, RL1–RL3, RP1/RP2, MA1/MA2, RT1/RT2, CR1–CR3, SU1, DB1–DB3, EV1/EV2/EV4, SL1 (PLAUSIBLE), SL2, F4, TA2, TA3, E2–E5, LN1, SE2, PR5, HP2, HP5, SS2, RS1, MS2, RT4–RT6, RX1, RX2, RX4, RX6, RX8, CH3, NT2, AU2, AU3, PO2–PO4, ED4, ED5, CO2, CAL4, FZ3, AI3, AI4, LV2.

## BLOCKED / not checked
- Reactivation of an MLRO (MFA enrolment state after reactivation).
- Rate limiting (my driver disables the limiter); goAML XSD validation; adverse media (GDELT network); tesseract OCR success path; SMTP; HSTS and payment sign-up.
- `/system/*` endpoints: not called, per the rules.

## Files
`reports/daily/2026-12-15/mlro-user.md`, `mlro_user_drive.py`, `mlro-user-evidence/`.

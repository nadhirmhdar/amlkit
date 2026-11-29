# mlro-user report, 2026-11-29

**Headline: AMBER.** master is unchanged. The manual bulk rescreen (`/admin/rescreen`) reports the same success message on lists 5 days old as on fresh lists, and I found no staleness warning on the page it returns to. This is the third surface (after `/screen` and mobile `/screen`) that gives a verdict with no freshness caveat.

## Instructions I ran under
Routine "groAML daily: mlro-user". Local seeded instance only. No production access, no /system/* calls, no secrets, additive-only. The report goes to branch `routine/2026-11-29-mlro-user`, never master. After delivery I stop completely: no polling, CI re-checks or self-scheduled reminders.

## Base
origin/master = `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged since 11-25. The highest PR ref is still 468. Shortcut applied.

## What I did (driver mode `rescreen29`; evidence in `mlro-user-evidence/log_rescreen29.json`, `rescreen_stale_admin_page.txt`)
Onboarded two customers (one matching the UAE Local Terrorist List). Ran POST `/admin/rescreen` as the MLRO with fresh lists, then with every mandatory list backdated to 2026-11-20 (about 5 days).

| Step | Result |
|---|---|
| alerts before | 1 (the listed name) |
| rescreen, fresh lists | 303 to /admin, "Re-screened 2 name(s) across customers and related parties." |
| rescreen, stale lists | 303 to /admin, **identical** message |
| /admin page after the stale run | I found only static help text about the 24-hour rule. I did not find a breach banner or an age figure there. The compliance page and the dashboard do show the breach, as in the 11-25 report |
| audit | two `system.rescreen_all` rows by the MLRO, both identical, with no staleness detail |

## Findings
- **RS1, CONFIRMED, low-medium.** A rescreen against lists 5 days old reports the same success flash as one against fresh lists, and the audit row does not record list age. An MLRO clicking Rescreen after a failed refresh is told "Re-screened 2 name(s)" with no caveat. The rescreen's purpose is to catch new designations, and stale lists are exactly when it cannot. Suggested fix: append "Lists are N days old, so new designations may be missing" to the flash when any mandatory list is in breach, and put the oldest list age in the audit details.
- **SS2, extended.** The pattern is now web `/screen`, mobile `/screen` and `/admin/rescreen`. Only onboarding fails closed. A single shared "lists are stale" helper would cover all four.
- **RS2, PLAUSIBLE, low.** I could not confirm that the admin page has no banner at all. I compared text for the words breach, stale, 24 and overdue, and found only static help text. A visual check is not possible in this sandbox.

## Open from earlier reports (not re-verified today)
UBO1b, QU1/QU2, EX1–EX3, CL1/CL2, TX1–TX3, SO1, RL1–RL3, RP1/RP2, MA1/MA2, RT1/RT2, CR1–CR3, SU1, ED1/ED2, DB1–DB3, EV1/EV2/EV4, SL1 (PLAUSIBLE), SL2, F4, TA2, TA3, E2–E5, LN1, SE2, PR5, HP2, HP5, SS2, MS2.

## BLOCKED / not checked
- goAML XSD validation, adverse media (GDELT network), tesseract OCR success path, SMTP delivery, HSTS and payment sign-up.
- Rate limiting: my driver disables the limiter (`/admin/rescreen` is limited to 10/minute).
- The scheduled (cron) rescreen path: not exercised, because that goes through `/system/*`, which I must not call.
- `/system/*` endpoints, including `/system/grant-trial` from #468: not called, per the rules.

## Files
`reports/daily/2026-11-29/mlro-user.md`, `mlro_user_drive.py`, `mlro-user-evidence/`.

# mlro-user report, 2026-11-30

**Headline: GREEN for today's workflow, AMBER overall.** master is unchanged. I exercised record retention across onboard, close, reactivate and re-close. The retention date is set, shown to the MLRO in four places, and never shortens. I found two small gaps: it is missing from the customer CSV, and I found no disposal workflow for when the date passes. The stale-list findings (SS2, RS1) still stand.

## Instructions I ran under
Routine "groAML daily: mlro-user". Local seeded instance only. No production access, no /system/* calls, no secrets, additive-only. The report goes to branch `routine/2026-11-30-mlro-user`, never master. After delivery I stop completely: no polling, CI re-checks or self-scheduled reminders.

## Base
origin/master = `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged since 11-25. The highest PR ref is still 468. Shortcut applied.

## What I did (driver mode `retention30`; evidence in `mlro-user-evidence/log_retention30.json`, `retention_closed_page.txt`)
Onboarded one customer, then closed it (reason `customer_request`), reactivated it, closed it again, and read the retention date from the database, the customer page, the evidence pack, the audit trail and the CSV export.

| Step | `retention_until` | What the MLRO sees |
|---|---|---|
| after onboard | 2036-11-30 | customer page: "Records retained until 2036-11-30. Retained for 10 years (firm policy, which exceeds the statutory minimum…)" |
| close | 2036-11-30 | flash "Relationship closed. Records retained until 2036-11-30."; page shows the closure date, reason and retention date; the audit row carries `retention_until` |
| reactivate | unchanged (2036-11-30) | flash "Customer reactivated."; the audit row carries the retention date |
| close again | unchanged | same flash |
| evidence pack | 2036-11-30 | "Retention until 2036-11-30" beside the closure date and reason |

## Findings
- **RT3, REFUTED as a defect.** Retention is stamped at onboarding, visible at every step, extended-only (the code is documented as latest-of), audited, and set at 10 years, which the page states is firm policy above the statutory minimum. An MLRO can answer an inspector's "how long do you keep this?" from the customer page.
- **RT4, CONFIRMED, low.** `/customers.csv` has no retention column (header: reference, full_name, customer_type, sector, status, rating, risk_score, open_alerts, last_screened, review_overdue). An MLRO planning disposal of expired files cannot list them without opening each customer or the evidence pack. Suggested fix: add `status`-adjacent columns `exit_date` and `retention_until`.
- **RT5, CONFIRMED, informational.** I found no route to dispose of or anonymise a customer record once retention lapses, and none for a data-subject erasure request. The only delete route in the code is for sign-up applications. This is probably intended (append-only audit design), but a firm needs a documented manual procedure.
- **RT6, PLAUSIBLE, low.** `exit_date` is cleared on reactivate, so the earlier closure survives only in the audit trail. That is consistent with "latest-of", but the customer page then shows no history of previous closures. I did not check whether the page lists them from audit.

## Open from earlier reports (not re-verified today)
UBO1b, QU1/QU2, EX1–EX3, CL1/CL2, TX1–TX3, SO1, RL1–RL3, RP1/RP2, MA1/MA2, RT1/RT2, CR1–CR3, SU1, ED1/ED2, DB1–DB3, EV1/EV2/EV4, SL1 (PLAUSIBLE), SL2, F4, TA2, TA3, E2–E5, LN1, SE2, PR5, HP2, HP5, SS2 (web and mobile), RS1, MS2.

## BLOCKED / not checked
- goAML XSD validation, adverse media (GDELT network), tesseract OCR success path, SMTP delivery, HSTS and payment sign-up.
- Rate limiting: my driver disables the limiter.
- Retention extension after a later transaction or STR on a closed customer (`extend_closed_retention`): not exercised.
- Whether a freeze obligation or filed STR extends retention beyond closure + 10 years: not tested.
- `/system/*` endpoints, including `/system/grant-trial` from #468: not called, per the rules.

## Files
`reports/daily/2026-11-30/mlro-user.md`, `mlro_user_drive.py`, `mlro-user-evidence/`.

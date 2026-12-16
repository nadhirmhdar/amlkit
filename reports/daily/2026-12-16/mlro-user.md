# mlro-user report, 2026-12-16

**Headline: AMBER.** master is unchanged. An officer alone can close, and later flip, a high-severity transaction-monitoring (KYT) alert on mobile, with no second reviewer and no note required on a confirmed hit.

## Instructions I ran under
Routine "groAML daily: mlro-user". Local seeded instance only. No production, no /system/*, no secrets, additive-only. Report goes to branch `routine/2026-12-16-mlro-user`, never master. After delivery I stop: no polling, no CI re-checks, no reminders.

## Base
origin/master = `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged since 11-25. Highest PR ref still 468. Shortcut applied: one new workflow, KYT transaction alert disposition via the mobile API (`txn16`, log in `mlro-user-evidence/log_txn16.json`).

## What I did
Onboarded a customer, posted six cash transactions as an officer, and dispositioned the resulting alerts.

| Step | Result |
|---|---|
| 70,000 and 65,000 AED cash | `large_cash`, severity high, 2 alerts |
| 40,000 AED, counterparty IR | `high_risk_country`, medium |
| 9,500 / 9,400 / 9,300 AED cash in three days | only the 9,400 posting raised `structuring` (high); 9,500 and 9,300 raised nothing |
| Officer sets high alert to `true_positive`, empty note | 200 OK |
| Same officer flips that closed alert to `false_positive` with a one-line reason | 200 OK; row now shows false_positive, dispositioned_by the officer |
| Audit rows for those two actions | 2 (history survives in the audit trail only) |
| Officer closes a second high alert as FP with note "ok ok ok ok ok" (14 chars) | 200 OK |
| Status `escalated` | 400, only true/false positive exist |
| Link from a KYT alert to an STR/report | none in the API paths |
| Web page for KYT alerts at `/transactions` | 404 (may simply be a different URL; not checked further) |

## Findings
- **KY1, CONFIRMED, medium (known design, operational risk).** Code says the missing four-eyes on KYT is deliberate, but a high-severity `large_cash` or `structuring` alert is closed by one officer with a 10-character note. Sanctions alerts need a second person. Suggest at least MLRO-only close for `high`, or a reviewer step.
- **KY2, CONFIRMED, medium.** A closed alert can be re-dispositioned by anyone, any number of times. The alert row keeps only the last decision; earlier ones live only in audit. A confirmed true positive can be quietly turned into a false positive.
- **KY3, CONFIRMED, low.** `true_positive` needs no note, and the false-positive note check is a length count, so filler text passes.
- **KY4, CONFIRMED, medium.** No escalate or "file STR" action, and no link from a KYT alert to a report. A true positive is a dead end; the MLRO has to start the STR by hand, with nothing tying it to the alert.
- **KY5, PLAUSIBLE, medium.** Structuring fired once for three sub-threshold cash postings (9,500 / 9,400 / 9,300). I did not see which rule threshold or window applies, so I cannot say whether the 9,300 and 9,500 postings were correctly missed. Worth a rule-explanation line on the alert.
- **KY6, REFUTED.** Dispositions are audited with actor, status and note; tenant ownership is checked in the update; invalid status is rejected.

## Still open, most important first
FZ1 and NT1 (high). Then RA1 (medium, 12-15), ED3, CAL1–CAL3, PO1, CH1, FZ2, MB1, AI1, AI2, LV1, RA2 and the long standing list from earlier reports (UBO1b, QU1/QU2, EX1–EX3, CL1/CL2, TX1–TX3, SO1, RL1–RL3, RP1/RP2, MA1/MA2, RT1/RT2, CR1–CR3, SU1, DB1–DB3, EV1/EV2/EV4, SL1, SL2, F4, TA2, TA3, E2–E5, LN1, SE2, PR5, HP2, HP5, SS2, RS1, MS2, RT4–RT6, RX1, RX2, RX4, RX6, RX8, CH3, NT2, AU2, AU3, PO2–PO4, ED4, ED5, CO2, CAL4, FZ3, AI3, AI4, LV2).

## BLOCKED / not checked
- Web UI for KYT alerts (URL not found at `/transactions`); only the mobile API was driven.
- Reading the KYT rule thresholds from the app (I judged from outside).
- Rate limiting (driver disables it), goAML XSD validation, adverse media (GDELT), tesseract OCR, SMTP, HSTS and payment sign-up. `/system/*` and production: not touched.

## Files
`reports/daily/2026-12-16/mlro-user.md`, `mlro_user_drive.py`, `mlro-user-evidence/`.

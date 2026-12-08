# mlro-user report, 2026-12-08

**Headline: AMBER.** master is unchanged. A customer's recorded details (name, date of birth, nationality, ID, address) cannot be corrected after onboarding, so a data-entry error means a second customer record and a wrongly screened original that stays active.

## Instructions I ran under
Routine "groAML daily: mlro-user". Local seeded instance only. No production access, no /system/* calls, no secrets, additive-only. The report goes to branch `routine/2026-12-08-mlro-user`, never master. After delivery I stop completely: no polling, CI re-checks or self-scheduled reminders.

## Base
origin/master = `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged since 11-25. Highest PR ref is still 468. Shortcut applied: one new workflow, "correct a customer's details after onboarding". No earlier report covers it.

## What I did (driver mode `edit08`; evidence in `mlro-user-evidence/log_edit08.json`, `cust_page.html`)
I onboarded "Mohamed Al Rashidd" (typo) and looked for any way to fix it.

| Check | Result |
|---|---|
| Edit or correct control on the case file | none. Forms offered: close, periodic review, notes, signatures, transactions, UBO, adverse media |
| `POST`, `PUT`, `PATCH` on `/customers/1`, `/edit`, `/update` | 405 or 404 |
| Mobile API | only `PATCH /customers/{id}/risk-factors` (sector, delivery channel, cash level, jurisdiction tier, structure); no identity fields |
| Re-onboard the corrected name under the same reference | refused: "Reference 'EDT-1' already exists." |
| Re-onboard under a new reference (EDT-1b) | accepted, no duplicate warning; two active records for the same person |
| Close the typo record | possible, but the exit reasons offered are customer request, outside risk appetite, STR/SAR filed, CDD could not be completed, deceased/dissolved, other. None says "recorded in error" |

## Findings
- **ED3, CONFIRMED, medium.** There is no way to correct a customer's identity details. Only empty fields can be filled, and only by a UAE PASS verification. A typo in a name or date of birth is therefore screened as typed and stays on the record; the corrected person needs a new reference, so the customer list, CSV, review calendar and retention clock hold a duplicate. In AML practice this matters twice: sanctions screening quality depends on the recorded name and DOB, and a regulator expects the file to show the correction and who made it. Suggested fix: an MLRO-only "correct details" action that re-screens, writes an audit row with old and new values, and requires a reason.
- **ED4, CONFIRMED, low.** The close form has no "entered in error / duplicate record" reason. Closing the typo record with "other" starts a ten-year retention clock on a record that should never have existed.
- **ED5, CONFIRMED, low.** Onboarding the same name and DOB again under a new reference gives no "possible duplicate" warning.
- **ED1/ED2 (open from earlier days)** may be related; I did not re-check them.

## Still open and most important
**NT1 (high, 12-05):** an exact name plus DOB match to a UN-listed person is dropped when the declared nationality differs from the listed country. **PO1 (medium, 12-06):** a wrong-category policy upload archives the live AML policy. **CH1 (medium, 12-04):** the changelog stops at 1 November 2026.

Others, not re-verified today: UBO1b, QU1/QU2, EX1–EX3, CL1/CL2, TX1–TX3, SO1, RL1–RL3, RP1/RP2, MA1/MA2, RT1/RT2, CR1–CR3, SU1, DB1–DB3, EV1/EV2/EV4, SL1 (PLAUSIBLE), SL2, F4, TA2, TA3, E2–E5, LN1, SE2, PR5, HP2, HP5, SS2, RS1, MS2, RT4–RT6, RX1, RX2, RX4, RX6, RX8, CH3, NT2, AU2, AU3, PO2–PO4.

## BLOCKED / not checked
- The UAE PASS backfill path (needs the UAE PASS sandbox network).
- Rate limiting (my driver disables the limiter); goAML XSD validation; adverse media (GDELT network); tesseract OCR success path; SMTP delivery; HSTS and payment sign-up.
- `/system/*` endpoints: not called, per the rules.

## Files
`reports/daily/2026-12-08/mlro-user.md`, `mlro_user_drive.py`, `mlro-user-evidence/`.

# mlro-user report, 2026-12-18

**Headline: AMBER.** master is unchanged. Typed signatures and case notes work and are audited, but a "customer" signature is whatever an operator types, and nothing in the product lets me prove it was not edited later.

## Instructions I ran under
Routine "groAML daily: mlro-user". Local seeded instance only. No production, no /system/*, no secrets, additive-only. Report goes to branch `routine/2026-12-18-mlro-user`, never master. After delivery I stop: no polling, no CI re-checks, no reminders.

## Base
origin/master = `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged since 11-25. Highest PR ref still 468. Shortcut applied: one new workflow, case notes and typed signatures on the mobile API (`sig18`, log in `mlro-user-evidence/log_sig18.json`).

## What I did
Onboarded a customer, added notes and signatures as an officer, then looked at the stored rows.

| Step | Result |
|---|---|
| Note, then a blank note | 200, then 400 "cannot be empty" |
| 200,000-character note | 200, accepted |
| Signature with the customer's name | 200 |
| Signature with a different name, role `customer` | 200 |
| Identical signature twice | 200 both; second row has the same hash |
| Role "President of Mars" | 200, free text |
| Stored rows | signed_by is the officer; ip_address is the literal string `testclient` (test harness) |
| Edit or delete routes for notes and signatures | none in the API |
| Direct UPDATE on `signatures` and `case_notes` in the DB | allowed (no trigger); the stored hash then no longer matches a recompute |
| Customer detail API | returns signatures and notes |
| Web case file | shows signatures; note text not found in the page text (may be on another tab, not checked) |

## Findings
- **SG1, CONFIRMED, medium.** A signature is typed by the operator. The signer name and role are not checked against the customer, so an operator can record "customer" consent from any name. `signed_by` shows the operator, which is honest, but the page offers nothing like "signed on behalf, evidence: attached document".
- **SG2, CONFIRMED, medium (design gap).** The content hash is stored, but nothing in the web or API checks it, and `signatures` and `case_notes` have no append-only trigger (the audit log does). In my test DB a direct edit left the row changed and the hash stale, so the tamper is detectable only if someone recomputes. The hash also leaves out the signing date and the customer, so the same text signed for another customer gets the same hash. The tamper test needs database access, not an app route, so this is a hardening point, not an exploit.
- **SG3, CONFIRMED, low.** Identical signatures can be recorded repeatedly with no duplicate notice. Role is free text.
- **SG4, CONFIRMED, low.** A 200,000-character note is accepted; no cap on notes.
- **SG5, PLAUSIBLE, low.** Note text not seen on the web case file. I did not check other tabs, so I am not calling it a defect.
- **SG6, REFUTED.** Tenant ownership is checked on both writes, blank notes are refused, no edit or delete route exists, and each action writes an audit row.

## Still open, most important first
FZ1 and NT1 (high). Then RA1, KY1, KY2, KY4, DC1, DC2, ED3, CAL1–CAL3, PO1, CH1, FZ2, MB1, AI1, AI2, LV1, and the long standing list from earlier reports (UBO1b, QU1/QU2, EX1–EX3, CL1/CL2, TX1–TX3, SO1, RL1–RL3, RP1/RP2, MA1/MA2, RT1/RT2, CR1–CR3, SU1, DB1–DB3, EV1/EV2/EV4, SL1, SL2, F4, TA2, TA3, E2–E5, LN1, SE2, PR5, HP2, HP5, SS2, RS1, MS2, RT4–RT6, RX1, RX2, RX4, RX6, RX8, CH3, NT2, AU2, AU3, PO2–PO4, ED4, ED5, CO2, CAL4, FZ3, AI3, AI4, LV2, RA2, KY3, KY5, DC3–DC6).

## BLOCKED / not checked
- Real client IP capture behind the proxy (test harness shows `testclient`).
- Web signature form and the notes tab on the web case file.
- Rate limiting (driver disables it), goAML XSD validation, adverse media (GDELT), tesseract OCR, SMTP, HSTS and payment sign-up. `/system/*` and production: not touched.

## Files
`reports/daily/2026-12-18/mlro-user.md`, `mlro_user_drive.py`, `mlro-user-evidence/`.

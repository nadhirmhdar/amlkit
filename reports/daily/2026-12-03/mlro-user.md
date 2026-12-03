# mlro-user report, 2026-12-03

**Headline: GREEN for today's workflow, AMBER overall.** master is unchanged. Finalising a report over the mobile API extends retention exactly like the web (audit row, extend-only), and a second finalise or an edit after finalisation is refused with a clear 409. That closes the last retention path I had not driven. Open items from earlier days still stand, mainly RX1/RX2 (future-dated and closed-customer transactions) and the stale-list gaps SS2 and RS1.

## Instructions I ran under
Routine "groAML daily: mlro-user". Local seeded instance only. No production access, no /system/* calls, no secrets, additive-only. The report goes to branch `routine/2026-12-03-mlro-user`, never master. After delivery I stop completely: no polling, CI re-checks or self-scheduled reminders.

## Base
origin/master = `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged since 11-25. The highest PR ref is still 468. Shortcut applied.

## What I did (driver mode `mobret03`; evidence in `mlro-user-evidence/log_mobret03.json`)
I onboarded one customer, forced `retention_until` to 2030-01-01 in the DB, logged in over the mobile API as the MLRO (bearer token plus TOTP), saved a valid STR, finalised it, then tried to finalise and edit it again.

| Step | Result |
|---|---|
| `POST /api/v1/reports` (valid STR) | 200, `report_id: 1`; retention unchanged (2030-01-01) while it is a draft |
| `POST /api/v1/reports/1/submit` | 200 `finalized:true`, `fiu_transmission:"manual"`, "Download the goAML XML and upload it manually to the UAE FIU goAML portal." Retention moved to **2036-12-03** |
| audit | one `retention.extended` row: from 2030-01-01, to 2036-12-03, trigger `report.finalized` |
| submit the same report again | **409** "Report has already been finalized." Retention unchanged, no second audit row |
| re-save the finalised report with edited text | **409** "Report 1 has been finalized and can no longer be edited." |

## Findings
- **RX7, REFUTED as a defect.** Mobile finalisation matches the web: retention extends, one audit row, no duplicate on retry, and a finalised report is immutable. The response states plainly that nothing has been sent to the FIU, which stops an MLRO assuming it has been filed.
- **RX8, CONFIRMED, informational.** The finalise response does not include the new retention date, though the mobile close does. Same gap as RX4.
- **RX1/RX2, still open** (see 12-01 and 12-02): no future-date validation on transactions, and transactions are accepted on closed customers.

## Open from earlier reports (not re-verified today)
UBO1b, QU1/QU2, EX1–EX3, CL1/CL2, TX1–TX3, SO1, RL1–RL3, RP1/RP2, MA1/MA2, RT1/RT2, CR1–CR3, SU1, ED1/ED2, DB1–DB3, EV1/EV2/EV4, SL1 (PLAUSIBLE), SL2, F4, TA2, TA3, E2–E5, LN1, SE2, PR5, HP2, HP5, SS2, RS1, MS2, RT4, RT5, RT6, RX1, RX2, RX4, RX6.

## BLOCKED / not checked
- goAML XSD validation (no FIU schema), adverse media (GDELT network), tesseract OCR success path, SMTP delivery, HSTS and payment sign-up.
- Rate limiting: my driver disables the limiter.
- Finalisation by a non-MLRO officer over mobile: covered on 11-11, not repeated.
- `/system/*` endpoints, including `/system/grant-trial` from #468: not called, per the rules.

## Files
`reports/daily/2026-12-03/mlro-user.md`, `mlro_user_drive.py`, `mlro-user-evidence/`.

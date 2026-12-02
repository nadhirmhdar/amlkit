# mlro-user report, 2026-12-02

**Headline: AMBER.** master is unchanged. Retention also extends correctly when an STR is finalised, with an audit row. Yesterday's RX1 and RX2 reproduce on the mobile API, which accepts a 2099-dated transaction on a closed customer and moves retention to 2109-01-01.

## Instructions I ran under
Routine "groAML daily: mlro-user". Local seeded instance only. No production access, no /system/* calls, no secrets, additive-only. The report goes to branch `routine/2026-12-02-mlro-user`, never master. After delivery I stop completely: no polling, CI re-checks or self-scheduled reminders.

## Base
origin/master = `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged since 11-25. The highest PR ref is still 468. Shortcut applied.

## What I did (driver mode `retsub02`; evidence in `mlro-user-evidence/log_retsub02.json`)
These are the two paths I listed as not exercised on 12-01.

| Step | Result |
|---|---|
| customer 1 onboarded; I forced `retention_until` to 2030-01-01 in the DB | 2030-01-01 |
| create a STR draft and try to finalise it | refused: "Cannot finalize report: the goAML export requires source account number; destination account number. The report is still a draft…" (a clear, actionable message) |
| fill in the accounts and finalise (web) | "Report finalized in groAML. It has not been sent to the UAE FIU; download the goAML XML and file it manually via the goAML portal." Retention moved to **2036-12-02**; audit row `retention.extended`, from 2030-01-01 to 2036-12-02, trigger `report.finalized` |
| mobile close (`POST /api/v1/customers/1/close`, body `reason` + `note`) | 200, returns `retention_until` 2036-12-02 and `exit_date` 2026-12-02 |
| mobile `POST /transactions` dated 2099-01-01 on the closed customer | 200, `triggered_rules: []`; retention moved to **2109-01-01** |

## Findings
- **RX5, REFUTED as a defect.** Finalising a STR extends retention to finalisation date + 10 years and writes an audit row. This was the open item from 12-01. The pre-finalise check (missing account numbers) fails closed with a message that tells the MLRO exactly what to fix.
- **RX1, CONFIRMED on mobile, medium.** The mobile endpoint has the same missing date validation as the web. A mistyped year permanently moves the retention date.
- **RX2, CONFIRMED on mobile, low-medium.** The mobile app also accepts a transaction on a closed customer with no warning. The response is just the transaction id and an empty `triggered_rules`. It does not carry the new retention date, so a mobile user cannot see that the date moved (RX4).
- **RX6, CONFIRMED, informational.** A mobile close returns the retention date directly, which is good for the user. The mobile close error for a wrong body field is a raw 422 listing "reason" as missing, so the mobile client has to guess field names. The web form calls the same field `exit_reason`, so the web and mobile names differ.

## Open from earlier reports (not re-verified today)
UBO1b, QU1/QU2, EX1–EX3, CL1/CL2, TX1–TX3, SO1, RL1–RL3, RP1/RP2, MA1/MA2, RT1/RT2, CR1–CR3, SU1, ED1/ED2, DB1–DB3, EV1/EV2/EV4, SL1 (PLAUSIBLE), SL2, F4, TA2, TA3, E2–E5, LN1, SE2, PR5, HP2, HP5, SS2, RS1, MS2, RT4, RT5, RT6, RX4.

## BLOCKED / not checked
- goAML XSD validation, adverse media (GDELT network), tesseract OCR success path, SMTP delivery, HSTS and payment sign-up.
- Rate limiting: my driver disables the limiter.
- Retention via a mobile STR finalisation (`/api/v1/reports/{id}/submit`): code calls `recompute_retention` there, but I did not drive it.
- `/system/*` endpoints, including `/system/grant-trial` from #468: not called, per the rules.

## Files
`reports/daily/2026-12-02/mlro-user.md`, `mlro_user_drive.py`, `mlro-user-evidence/`.

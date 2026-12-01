# mlro-user report, 2026-12-01

**Headline: AMBER.** master is unchanged. Retention extension works as designed (latest-of, extend-only, audited), but a single typo'd transaction date pushes a customer's retention date out for good. For example, 2099-01-01 gives "Records retained until 2109-01-01", and the app cannot shorten it.

## Instructions I ran under
Routine "groAML daily: mlro-user". Local seeded instance only. No production access, no /system/* calls, no secrets, additive-only. The report goes to branch `routine/2026-12-01-mlro-user`, never master. After delivery I stop completely: no polling, CI re-checks or self-scheduled reminders.

## Base
origin/master = `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged since 11-25. The highest PR ref is still 468. Shortcut applied.

## What I did (driver mode `retext01`; evidence in `mlro-user-evidence/log_retext01.json`)
This is the retention-extension path I listed as not exercised on 11-30. I onboarded one customer, recorded transactions through the web form, closed the customer, then recorded more transactions with different dates.

| Step | `retention_until` | Notes |
|---|---|---|
| onboard | 2036-12-01 | set at onboarding (+10 years) |
| txn dated today | 2036-12-01 | unchanged, as expected |
| close (2026-12-01) | 2036-12-01 | unchanged |
| txn dated 2031-05-05, on the closed customer | **2041-05-05** | accepted ("Transaction recorded. No rules triggered."); retention extended; audit row `retention.extended` (from, to, trigger `transaction.record`) |
| txn dated 2020-01-01 (backdated) | 2041-05-05 | unchanged, never shortens |
| txn dated 2099-01-01 | **2109-01-01** | accepted; retention extended to 2109; the customer page now says "Records retained until 2109-01-01" |

## Findings
- **RX1, CONFIRMED, medium.** The transaction form accepts any date, including one in the far future. Because retention only ever extends, one mistyped year permanently moves a customer's disposal date by up to decades. I found no way in the web app to correct it (no edit or void for a transaction, no retention override). Retention here is also a privacy and data-minimisation matter: over-retaining is a PDPL exposure. Suggested fix: reject transaction dates after today plus a small tolerance, and give the MLRO an audited correction path.
- **RX2, CONFIRMED, low-medium.** A transaction can be recorded against a CLOSED customer with the message "Transaction recorded. No rules triggered." and no warning that the relationship is closed. Activity on a closed relationship is itself a red flag (possible dormant-account misuse) and should at least be flagged to the MLRO. It also silently extends retention, which is why RX1 matters.
- **RX3, REFUTED as a defect.** The retention logic itself (latest-of, extend-only, audit row with old and new date and trigger, no PII in the row) behaves as documented. A backdated transaction does not shorten the date.
- **RX4, CONFIRMED, informational.** The flash on transaction entry says nothing when retention is extended. The MLRO learns it only from the customer page or the audit trail.

## Open from earlier reports (not re-verified today)
UBO1b, QU1/QU2, EX1–EX3, CL1/CL2, TX1–TX3 (operator-typed AED equivalent, same family as RX1), SO1, RL1–RL3, RP1/RP2, MA1/MA2, RT1/RT2, CR1–CR3, SU1, ED1/ED2, DB1–DB3, EV1/EV2/EV4, SL1 (PLAUSIBLE), SL2, F4, TA2, TA3, E2–E5, LN1, SE2, PR5, HP2, HP5, SS2, RS1, MS2, RT4, RT5, RT6.

## BLOCKED / not checked
- goAML XSD validation, adverse media (GDELT network), tesseract OCR success path, SMTP delivery, HSTS and payment sign-up.
- Rate limiting: my driver disables the limiter.
- Retention extension through a finalised STR (`reports/{id}/submit`, web and mobile): not exercised today.
- Mobile transaction endpoint with a future date: not tested.
- `/system/*` endpoints, including `/system/grant-trial` from #468: not called, per the rules.

## Files
`reports/daily/2026-12-01/mlro-user.md`, `mlro_user_drive.py`, `mlro-user-evidence/`.

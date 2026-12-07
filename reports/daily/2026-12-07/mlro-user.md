# mlro-user report, 2026-12-07

**Headline: GREEN.** master is unchanged and a second organisation could not see, download or change anything belonging to the first across the Policies, audit, rule-config, alerts and customer pages. Open items from earlier days (NT1 high, PO1, CH1) still stand.

## Instructions I ran under
Routine "groAML daily: mlro-user". Local seeded instance only. No production access, no /system/* calls, no secrets, additive-only. The report goes to branch `routine/2026-12-07-mlro-user`, never master. After delivery I stop completely: no polling, CI re-checks or self-scheduled reminders.

## Base
origin/master = `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged since 11-25. Highest PR ref is still 468. Shortcut applied. Most MLRO pages have been walked in earlier reports (I checked: rule-config 10-04/10-07, alert assign and ageing, feedback, privacy, ops status), so I tested the two pages I added last, Policies (12-06) and audit (12-05), for tenant isolation, plus the rule-config and alert pages.

## What I did (driver mode `iso07`; evidence in `mlro-user-evidence/log_iso07.json`)
Org 1 uploaded a policy titled "ORG1 SECRET POLICY" and onboarded a customer. A second, separately registered org then tried the following.

| Request from org 2 | Result |
|---|---|
| `/policies` | org 1's title not shown |
| `/policies/1/download`, `/policies/2/download` (org 1's ids) | 404, no bytes |
| `/audit` | no org 1 rows |
| `/audit/export` | 200, 5 rows (its own), no org 1 content |
| `/admin/rule-config` POST (threshold 99,999) | org 1's threshold stays 55,000 |
| `/customers/1` | 303, no name leak |
| `/alerts/1/panel` | 404 |
| `/alerts.csv`, `/customers.csv`, `/reports` | 200, no org 1 content |
| Org 2 uploads a policy | org 1 does not see it |

## Findings
- **ISO1, REFUTED as a defect.** No cross-tenant leak found on these pages. This extends the 11-05 and earlier isolation checks to Policies and audit.
- No new defects today.

## Still open and most important
**NT1 (high, 12-05):** an exact name plus DOB match to a UN-listed person is dropped when the declared nationality differs from the listed country. **PO1 (medium, 12-06):** a wrong-category policy upload archives the live AML policy. **CH1 (medium, 12-04):** the changelog stops at 1 November 2026.

Others, not re-verified today: UBO1b, QU1/QU2, EX1–EX3, CL1/CL2, TX1–TX3, SO1, RL1–RL3, RP1/RP2, MA1/MA2, RT1/RT2, CR1–CR3, SU1, ED1/ED2, DB1–DB3, EV1/EV2/EV4, SL1 (PLAUSIBLE), SL2, F4, TA2, TA3, E2–E5, LN1, SE2, PR5, HP2, HP5, SS2, RS1, MS2, RT4–RT6, RX1, RX2, RX4, RX6, RX8, CH3, NT2, AU2, AU3, PO2–PO4.

## BLOCKED / not checked
- Rate limiting (my driver disables the limiter); goAML XSD validation; adverse media (GDELT network); tesseract OCR success path; SMTP delivery; HSTS and payment sign-up.
- Mobile API isolation for the new pages (no mobile equivalents).
- `/system/*` endpoints: not called, per the rules.

## Files
`reports/daily/2026-12-07/mlro-user.md`, `mlro_user_drive.py`, `mlro-user-evidence/`.

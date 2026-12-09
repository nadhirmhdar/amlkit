# mlro-user report, 2026-12-09

**Headline: GREEN.** master is unchanged. Ordinary MLROs cannot reach the vendor super-admin console, and when a super-admin does open a firm's alerts or customers, that firm's MLRO can see it in their own audit trail and CSV export.

## Instructions I ran under
Routine "groAML daily: mlro-user". Local seeded instance only. No production access, no /system/* calls, no secrets, additive-only. The report goes to branch `routine/2026-12-09-mlro-user`, never master. After delivery I stop completely: no polling, CI re-checks or self-scheduled reminders.

## Base
origin/master = `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged since 11-25. Highest PR ref is still 468. Shortcut applied: one new workflow, the multi-org `/console`, which no earlier report touched. The question an MLRO has: "who at the vendor can see my customers, and would I know?"

## What I did (driver mode `console09`; evidence in `mlro-user-evidence/log_console09.json`)
Org 1 onboarded a customer that raised a sanctions alert. I then called the console routes as org 1's MLRO, as org 2's MLRO, and anonymously. To test the super-admin view I set the flag on org 2's operator directly in my throwaway database (the `/system` route that normally grants it is off limits).

| Request | Result |
|---|---|
| Org 1 or org 2 MLRO: `/console`, `/console/org/1/alerts`, `/console/org/1/customers` | 303 back to `/` or `/console`; no data |
| Anonymous `/console` | 303 to /login |
| Super-admin: `/console/org/1/alerts` and `/customers` | 200, shows org 1's alert and customer (by design) |
| Org 1's `/audit` and `/audit/export` after that | rows `console.org_alerts.view` and `console.org_customers.view` with the viewer's email and `super_admin_org_id`, for each view including the status filter used |

## Findings
- **CO1, REFUTED as a defect.** Access to the console is closed to ordinary operators, and every cross-tenant drill-down is written into the viewed firm's own audit trail, so the MLRO can answer a regulator's "who accessed this data" question.
- **CO2, PLAUSIBLE, low.** The drill-down shows sanctions alerts and customer details to a vendor operator. That is a tipping-off and confidentiality point rather than a code defect. The privacy page should say that support staff can open a firm's data and that every such access is logged. I did not check the privacy wording today, and I do not know what the contract says. The overview page `/console` itself is not audited per view; I only checked the drill-downs.
- No new defects today.

## Still open and most important
**NT1 (high, 12-05):** an exact name plus DOB match to a UN-listed person is dropped when the declared nationality differs from the listed country. **ED3 (medium, 12-08):** customer details cannot be corrected after onboarding. **PO1 (medium, 12-06):** a wrong-category policy upload archives the live AML policy. **CH1 (medium, 12-04):** the changelog stops at 1 November 2026.

Others, not re-verified today: UBO1b, QU1/QU2, EX1–EX3, CL1/CL2, TX1–TX3, SO1, RL1–RL3, RP1/RP2, MA1/MA2, RT1/RT2, CR1–CR3, SU1, DB1–DB3, EV1/EV2/EV4, SL1 (PLAUSIBLE), SL2, F4, TA2, TA3, E2–E5, LN1, SE2, PR5, HP2, HP5, SS2, RS1, MS2, RT4–RT6, RX1, RX2, RX4, RX6, RX8, CH3, NT2, AU2, AU3, PO2–PO4, ED4, ED5.

## BLOCKED / not checked
- How a real super-admin is granted (`/system/super-admin`): not called, per the rules.
- Privacy and contract wording about vendor access.
- Rate limiting (my driver disables the limiter); goAML XSD validation; adverse media (GDELT network); tesseract OCR success path; SMTP delivery; HSTS and payment sign-up.
- `/system/*` endpoints: not called, per the rules.

## Files
`reports/daily/2026-12-09/mlro-user.md`, `mlro_user_drive.py`, `mlro-user-evidence/`.

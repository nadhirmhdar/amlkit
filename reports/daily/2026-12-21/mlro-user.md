# mlro-user report, 2026-12-21

**Headline: AMBER.** master is unchanged. An officer alone can move a high-risk customer to low on mobile, and the only control is a 10-character reason that "aaaaaaaaaa" satisfies. The change is audited, but nobody approves it.

## Instructions I ran under
Routine "groAML daily: mlro-user". Local seeded instance only. No production, no /system/*, no secrets, additive-only. Report goes to branch `routine/2026-12-21-mlro-user`, never master. After delivery I stop: no polling, no CI re-checks, no reminders.

## Base
origin/master = `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged since 11-25. Highest PR ref still 468. Shortcut applied: one new workflow, risk downgrade controls on the mobile API (`dng21`, log in `mlro-user-evidence/log_dng21.json`).

## What I did
Onboarded two customers (a real-estate trader and a PEP from IR), then changed risk factors and ran periodic reviews as an officer. My first run used wrong factor names (rejected with a clear 422 listing the allowed values); I corrected them and re-ran.

| Step | Result |
|---|---|
| Officer raises factors (greylist, money exchange, cash) | 200, rating high, score 90, EDD required |
| Officer lowers all factors, no reason | 400, "lowers the risk rating from high to low. Provide a reason of at least 10 characters" |
| Same change, reason `aaaaaaaaaa` | 200, rating low, score 10, EDD no longer required |
| Audit | `customer.risk_factors_changed` with old/new, `downgrade: true`, reason as typed |
| Approval step for a downgrade | none; zero approval-type audit rows |
| Officer periodic review with short note | 400, note of 10+ characters required |
| Officer periodic review `no_change`, asking for rating "high" | 200, rating stays low; the requested rating is ignored without a message |
| PEP (domestic_pep, IR, rating high, score 115) | officer sets jurisdiction to `standard`, sector professional_services, reason "customer moved, reviewed": 200, rating medium (40), EDD still required |

## Findings
- **RK1, CONFIRMED, high (operationally).** High to low needs no second person. A filler reason passes, and the rating falls from high (EDD required) to low (EDD dropped, next review 3 years out). The reason check is a length count only. Suggest MLRO-only for any downgrade, or at least for high to low and for any PEP or sanctions-linked customer.
- **RK2, CONFIRMED, high (operationally).** On the PEP, the officer replaced the nationality-derived country risk (fatf_blacklist, 60 points) with `standard`, so the rating falls from high to medium. The customer is still IR and still a PEP. Country risk is a factor to be derived, not typed; overriding it should need MLRO approval and evidence, or be impossible without a change of nationality or residence.
- **RK3, CONFIRMED, low.** Periodic review accepts a requested rating that the system silently ignores for `no_change`. A reviewer who thinks they raised the rating gets 200 and nothing happens.
- **RK4, PLAUSIBLE, low.** For the PEP, the next review came out at 12 months, while the ruleset gives medium customers 24 months. A PEP rule may explain that, but the response doesn't say why.
- **RK5, REFUTED.** Periodic review cannot set a rating directly (the review recomputes and rejects a mismatch), `risk_changed` must be backed by factors, changes are audited with old and new values, and invalid factor values are refused with a clear message.

## Still open, most important first
- High: RK1, RK2, TH1, TH4, FZ1, NT1.
- Medium: RA1, KY1, KY2, KY4, SG1, SG2, DC1, DC2, ED3, CAL1–CAL3, PO1, CH1, FZ2, MB1, AI1, AI2, LV1, TH2, TH3.
- The long standing list from earlier reports (not re-verified today).

## BLOCKED / not checked
- The web risk-factor form (same code path on mobile only was driven; the web form was not).
- Whether a downgrade shows on any MLRO review queue or notification (none seen in the API; not checked in the UI).
- Rate limiting (driver disables it), goAML XSD validation, adverse media (GDELT), tesseract OCR, SMTP, HSTS and payment sign-up. `/system/*` and production: not touched.

## Files
`reports/daily/2026-12-21/mlro-user.md`, `mlro_user_drive.py`, `mlro-user-evidence/`.

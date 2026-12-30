# mlro-user report, 2026-12-30

**Headline: AMBER (low).** master is unchanged. The mobile UBO endpoints enforce totals, self-ownership and the 200-row cap, but a "NaN" ownership value crashes the request with a 500, and names and control types are not validated.

## Instructions I ran under
Routine "groAML daily: mlro-user". Local seeded instance only. No production, no /system/*, no secrets, additive-only. Report goes to branch `routine/2026-12-30-mlro-user`, never master. After delivery I stop: no polling, no CI re-checks, no reminders.

## Base
origin/master = `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged since 11-25. Highest PR ref still 468. Shortcut applied: one new workflow, the mobile UBO paths (`ubo30`; the web UBO form was covered yesterday). Log in `mlro-user-evidence/log_ubo30.json`.

## What I did
As an officer on the mobile API, against a legal customer "Gulf Trading LLC" and a natural-person customer.

| Step | Result |
|---|---|
| UBO 40% | 200, screened clear |
| Another 70% (total 110%) | 422 "cannot exceed 100%" |
| 101% | 422 |
| `NaN` as the percentage (raw JSON) | **500 Internal Server Error** |
| Customer's own name as its UBO | 422 "A customer cannot be recorded as its own beneficial owner" |
| Sanctioned UN name at 5% | 200 with the hit returned |
| Control type "wizard" | 200, accepted |
| Blank name | 422 |
| 10,000-character name | 200, accepted |
| UBO on a natural-person customer | 200, accepted |
| 197 more owners | stopped at 200 rows per customer: 422 "at most 200 owner records" |
| Onboarding with UBOs totalling 160% | 422; no customer rows left behind |

## Findings
- **UM1, CONFIRMED, low.** A JSON body with `"ownership_pct": NaN` returns a bare 500. The validator rejects it, but the error response tries to echo the value back as JSON and fails. Needs an authenticated login, so it is noise rather than an exposure, but any field validated the same way is likely affected. I tested only this endpoint.
- **UM2, CONFIRMED, low.** No length limit on a UBO name (10,000 characters accepted), which would bloat the customer page, screening and exports.
- **UM3, CONFIRMED, low (= UB2).** Invalid control type accepted on mobile too.
- **UM4, CONFIRMED, low.** A natural-person customer can be given beneficial owners (the risk model treats natural persons as fully transparent), so these rows are meaningless but stored.
- **UM5, REFUTED.** Totals, self-ownership, the 200-row cap and all-or-nothing onboarding with UBOs all behave correctly. UBO screening returns hits on mobile as on the web.

## Still open, most important first
- High: RK1, RK2, TH1, TH4, FZ1, NT1.
- Medium: RA1, KY1, KY2, KY4, SG1, SG2, DC1, DC2, ED3, CAL1–CAL3, PO1, CH1, FZ2, MB1, AI1, AI2, LV1, TH2, TH3, LK1, LK2, SL1, SL3, NO4, UB1, UB3.
- The long standing list from earlier reports (not re-verified today).

## BLOCKED / not checked
- Cross-firm UBO add on mobile: the other firm's MLRO was stopped by the MFA lock (`mfa_required`); the web equivalent was refused correctly yesterday.
- Other mobile float fields with the same NaN pattern (risk, transactions).
- goAML XSD validation, adverse media (GDELT), tesseract OCR, SMTP, HSTS, payment sign-up, rate limiting. `/system/*` and production: not touched.

## Files
`reports/daily/2026-12-30/mlro-user.md`, `mlro_user_drive.py`, `mlro-user-evidence/`.

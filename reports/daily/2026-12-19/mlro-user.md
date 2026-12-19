# mlro-user report, 2026-12-19

**Headline: AMBER.** master is unchanged. An MLRO can set the screening threshold to 1.0, which switches off fuzzy matching, in one call with no second approval, no warning and no record of the old value.

## Instructions I ran under
Routine "groAML daily: mlro-user". Local seeded instance only. No production, no /system/*, no secrets, additive-only. Report goes to branch `routine/2026-12-19-mlro-user`, never master. After delivery I stop: no polling, no CI re-checks, no reminders.

## Base
origin/master = `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged since 11-25. Highest PR ref still 468. Shortcut applied: one new workflow, the org alert threshold and MLRO password reset on the mobile admin API (`thr19`, log in `mlro-user-evidence/log_thr19.json`).

## What I did
Logged in as the officer and the MLRO (with TOTP), changed the threshold across the range, ran a near-miss screen, then reset the officer's password.

| Step | Result |
|---|---|
| Officer sets threshold | 403 |
| Threshold 0.0, 0.3, 1.5, -1 | 400, allowed range is 0.5 to 1.0 |
| Threshold 0.5, 0.999, 1.0 | 200 each; default shown as 0.85 |
| Screen "Mohammed Ali Al-Rashid" (listed: Mohammed Ali Hassan Al-Rashid) at 1.0 | `clear: true`, no hits, no low-confidence flag |
| Reset to default through the API | 200 |
| Audit rows | 4 `org.threshold_set`, detail only the new value; the reset to default has no audit row |
| Officer password reset by the MLRO | 200; the officer's old mobile token returns 401, old password stops working |
| MLRO sets the officer's password to a value the MLRO chose (even the MLRO's own) | 200 |
| Reset audit row | `operator.password_reset`, detail empty |

## Findings
- **TH1, CONFIRMED, high (operationally).** A threshold of 1.0 is accepted. At 1.0 a name missing one middle name (a typical sanctions-list variant) is cleared with no hit and no warning, though the same name hits at the default. There is no confirmation step, no second approver, no banner on screening pages saying a non-default threshold is active, and the result shows `low_confidence: false`. The 0.999 setting behaves the same way. Suggest a ceiling near 0.9, or an explicit "weaker than default" confirmation and a visible banner.
- **TH2, CONFIRMED, medium.** Audit stores only the new value, not the old one or who changed it from what. Resetting to default through the mobile API writes no audit row at all. (The web route also writes none on reset; only the value-set path audits.)
- **TH3, CONFIRMED, medium.** An MLRO sets another operator's password directly and is told nothing forces a change. The MLRO therefore knows a colleague's password. The reset is audited, but with no reason or detail. Suggest a one-time reset link, or a forced change at next login.
- **TH4, CONFIRMED, low.** Existing alerts opened before a threshold change are not flagged as having been produced under a different threshold. I did not test whether a customer already screened clear is rescreened after the change (it appears not).
- **TH5, REFUTED.** Officers cannot change either setting, the range check works, tenant scope holds, and a reset revokes the old token.

## Still open, most important first
- High: TH1, FZ1, NT1.
- Medium: RA1, KY1, KY2, KY4, SG1, SG2, DC1, DC2, ED3, CAL1–CAL3, PO1, CH1, FZ2, MB1, AI1, AI2, LV1, TH2, TH3.
- The long standing list from earlier reports (not re-verified today).

## BLOCKED / not checked
- Whether customers already screened are rescreened after a threshold change.
- The web admin form for the threshold and its banner (read from code only: same range check, audit only on set).
- Rate limiting (driver disables it), goAML XSD validation, adverse media (GDELT), tesseract OCR, SMTP, HSTS and payment sign-up. `/system/*` and production: not touched.

## Files
`reports/daily/2026-12-19/mlro-user.md`, `mlro_user_drive.py`, `mlro-user-evidence/`.

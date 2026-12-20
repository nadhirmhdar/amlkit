# mlro-user report, 2026-12-20

**Headline: AMBER.** master is unchanged. Yesterday's open question is answered: a customer cleared while the threshold was weakened stays cleared after the threshold is restored, until someone runs a manual rescreen, and nothing tells the MLRO to do that.

## Instructions I ran under
Routine "groAML daily: mlro-user". Local seeded instance only. No production, no /system/*, no secrets, additive-only. Report goes to branch `routine/2026-12-20-mlro-user`, never master. After delivery I stop: no polling, no CI re-checks, no reminders.

## Base
origin/master = `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged since 11-25. Highest PR ref still 468. Shortcut applied: one workflow, the threshold change on the web admin page and what it does to customers screened under it (`thr20`, log in `mlro-user-evidence/log_thr20.json`). It follows up TH1 to TH4 from 12-19.

## What I did
Set the threshold to 1.0 on the web admin form, onboarded a near-miss name, restored the default, then ran the manual rescreen.

| Step | Result |
|---|---|
| Web form: threshold 1.0 | accepted, message "Alert threshold set to 1.0." |
| Admin page afterwards | no "weaker than default" wording found; only the number |
| Dashboard | does not mention the threshold |
| Onboard "Mohammed Ali Al-Rashid" (IR, DOB 1968-01-01, a near-miss of a UN-listed person) at 1.0 | onboarded, no alert |
| Restore default (0.85) through the web form | message "reset to the engine default (0.85)" |
| Audit rows after the web reset | only the `org.threshold_set` 1.0 row; the reset is not audited |
| Alerts right after restoring | none; the customer is still clear |
| Manual rescreen (`/admin/rescreen`) | "Re-screened 1 name(s)... 1 new alert(s) raised" |

## Findings
- **TH4, CONFIRMED, high (operationally).** A weakened threshold leaves a lasting gap. A customer onboarded and cleared under 1.0 gets no alert once the default is back. The alert appears only after a manual rescreen. The admin page does not say "rescreen now" when the threshold is lowered back, and no rescreen is queued. Until the scheduled rescreen runs, the book holds a person who should have been flagged. Suggest: changing the threshold in either direction triggers a rescreen, or at least shows a banner offering it.
- **TH1, CONFIRMED (reconfirmed on web).** The web form accepts 1.0 as well, with no weaker-than-default notice on the admin page or dashboard.
- **TH2, CONFIRMED on web.** Resetting to default writes no audit row on the web route either, so the audit trail shows the weakening (1.0) and never shows when it ended. Audit also stores no old value or actor-visible reason.
- **TH6, REFUTED.** The manual rescreen does catch the missed customer and reports it clearly ("1 new alert raised — check Alerts").

## Still open, most important first
- High: TH1, TH4, FZ1, NT1.
- Medium: RA1, KY1, KY2, KY4, SG1, SG2, DC1, DC2, ED3, CAL1–CAL3, PO1, CH1, FZ2, MB1, AI1, AI2, LV1, TH2, TH3.
- The long standing list from earlier reports (not re-verified today).

## BLOCKED / not checked
- Whether the scheduled rescreen (a `/system` job) picks up the customer on its own, and how soon. I did not call `/system/*`, so I cannot say how long the gap lasts in production.
- Rate limiting (driver disables it), goAML XSD validation, adverse media (GDELT), tesseract OCR, SMTP, HSTS and payment sign-up. Production: not touched.

## Files
`reports/daily/2026-12-20/mlro-user.md`, `mlro_user_drive.py`, `mlro-user-evidence/`.

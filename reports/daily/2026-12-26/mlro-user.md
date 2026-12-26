# mlro-user report, 2026-12-26

**Headline: GREEN.** master is unchanged. The public quotation form (`/apply`) validates input, records consent with a version, stops header injection and script echo, and is invisible to a firm's own MLRO.

## Instructions I ran under
Routine "groAML daily: mlro-user". Local seeded instance only. No production, no /system/*, no secrets, additive-only. Report goes to branch `routine/2026-12-26-mlro-user`, never master. After delivery I stop: no polling, no CI re-checks, no reminders.

## Base
origin/master = `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged since 11-25. Highest PR ref still 468. Shortcut applied: one new workflow, the public `/apply` request form (`apply26`, log in `mlro-user-evidence/log_apply26.json`). It is the page a prospective firm (or a colleague you refer) uses, so the MLRO's name and contacts may be typed into it.

## What I did
As an anonymous visitor I submitted valid and hostile forms and then checked what was stored and who could see it.

| Step | Result |
|---|---|
| Valid submission | 303 to `/apply/thanks` |
| No consent box | form re-shown with "Please tick the box..." |
| Name and email carrying `\r\nBcc: victim@example.com` | rejected (form re-shown); line breaks are collapsed before anything reaches mail |
| `<script>` and `<img onerror>` in message and name, bad email | form re-shown, no raw tags in the page |
| Honeypot field filled | 303 to the thank-you page, nothing stored |
| Missing CSRF token | form re-shown with a token message |
| Stored row | name, email, message length, consent version `2026-10-v1`, consent time set, `email_delivery` "not_configured" |
| Audit | `application_submitted` with the id and delivery outcome only; no email or name in the log |
| Firm MLRO opens `/console`, `/admin/applications`, `/applications` | 303 (not super-admin), 404, 404 |

## Findings
- **AP1, REFUTED.** Validation, consent record with version, header-injection defence, escaping, honeypot and CSRF all behave as described in the code.
- **AP2, REFUTED.** Application data (name, email, phone) is not visible to a tenant MLRO and is kept out of the auth log, as the code comment about retention says.
- **AP3, CONFIRMED, low (known, in the project notes).** With no mail settings the request is saved and the visitor is thanked, but nobody is emailed ("not_configured"). In production this relies on `AMLKIT_QUOTE_TO` and the mail settings being present; I cannot check production.
- **AP4, PLAUSIBLE, low.** The visitor gets no confirmation email or reference number, so a firm cannot tell whether their request arrived beyond the thank-you page. I did not read the thank-you page text.
- **AP5, NOT TESTED.** The 5 per hour and 30 per day limits (driver disables the limiter).

## Still open, most important first
- High: RK1, RK2, TH1, TH4, FZ1, NT1.
- Medium: RA1, KY1, KY2, KY4, SG1, SG2, DC1, DC2, ED3, CAL1–CAL3, PO1, CH1, FZ2, MB1, AI1, AI2, LV1, TH2, TH3, LK1, LK2.
- The long standing list from earlier reports (not re-verified today).

## BLOCKED / not checked
- Applications viewer for the platform operator (needs a super-admin and the console; I confirmed only that a tenant MLRO cannot reach it).
- Email delivery of the notice, and the 5 per hour limit.
- goAML XSD validation, adverse media (GDELT), tesseract OCR, HSTS and payment sign-up. `/system/*` and production: not touched.

## Files
`reports/daily/2026-12-26/mlro-user.md`, `mlro_user_drive.py`, `mlro-user-evidence/`.

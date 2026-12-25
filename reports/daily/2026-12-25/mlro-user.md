# mlro-user report, 2026-12-25

**Headline: GREEN.** master is unchanged. The in-app feedback widget is safe against script injection, spreadsheet formulas and cross-firm reads. Its CSV export masks Emirates IDs and emails but only part of what staff paste into feedback.

## Instructions I ran under
Routine "groAML daily: mlro-user". Local seeded instance only. No production, no /system/*, no secrets, additive-only. Report goes to branch `routine/2026-12-25-mlro-user`, never master. After delivery I stop: no polling, no CI re-checks, no reminders.

## Base
origin/master = `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged since 11-25. Highest PR ref still 468. Shortcut applied: one new workflow, the feedback widget and its MLRO viewer and CSV (`fb25`, `fb25b`, logs in `mlro-user-evidence/`).

## What I did
An officer submitted feedback containing customer data, scripts and formulas; the MLRO read and exported it; another firm and an anonymous visitor tried to read or write.

| Step | Result |
|---|---|
| Officer submits feedback naming a customer, an Emirates ID and a passport | 200 |
| `<script>` and `<img onerror>` in the message, `"><script>` in the page field | 200; MLRO page shows them escaped, no raw tags |
| 5,001-character message | 400, "maximum 5000 characters" |
| Message `=HYPERLINK(...)` | stored; CSV shows it with a leading `'` |
| Officer opens `/admin/feedback` | 303 to `/` (not shown) |
| Officer exports feedback | 403 |
| MLRO page | shows author and page; customer data visible in the page (inside the firm, expected) |
| Other firm's MLRO | sees none of it |
| Anonymous submit | 401 |
| Audit | `feedback.submit` with the page only, not the text |

My first PII test used a made-up Emirates ID that fails the Luhn check, so it was not redacted. I re-ran with a valid one before judging.

| CSV redaction test (second run) | Masked in the export? |
|---|---|
| Emirates ID with dashes, Luhn-valid | yes |
| Emirates ID without dashes | yes |
| Email address | yes |
| `passport X1234567`, `passport no: X1234567`, `Passport Number X1234567` | yes |
| `passport 'X1234567'` (quoted), `my passport is X1234567` | no |
| `passport number is X1234567` | the word "number" is masked, the number is not |
| IBAN, UAE phone number | no |

## Findings
- **FB1, CONFIRMED, low.** The export's PII masking is label-based and best-effort. A passport number with a quote or a word between the label and the number, an IBAN and a phone number all go out in the CSV. Fine if the CSV never leaves the firm; the code comment and the page do not tell staff what is and is not masked, and the widget invites free text on any page, including customer pages.
- **FB2, CONFIRMED, low.** The redaction of "passport number is X1234567" masks the wrong token, so the number survives while the word "number" is hidden. A cosmetic symptom of the same pattern limit.
- **FB3, CONFIRMED, low.** Feedback text has no warning "do not enter customer data", and the MLRO page shows it unmasked. Nothing in this run shows the text leaving the firm, so I rate the risk low; whether pilot feedback reaches the vendor is not visible from the app.
- **FB4, REFUTED.** Script injection, formula injection, size cap, role gating, tenant isolation and anonymous access all hold.

## Still open, most important first
- High: RK1, RK2, TH1, TH4, FZ1, NT1.
- Medium: RA1, KY1, KY2, KY4, SG1, SG2, DC1, DC2, ED3, CAL1–CAL3, PO1, CH1, FZ2, MB1, AI1, AI2, LV1, TH2, TH3, LK1, LK2.
- The long standing list from earlier reports (not re-verified today).

## BLOCKED / not checked
- Whether feedback is sent anywhere outside the firm (the app shows no forwarding; vendor-side handling is not visible).
- The widget's front-end behaviour in a browser (driven by HTTP only).
- Rate limiting (driver disables it), goAML XSD validation, adverse media (GDELT), tesseract OCR, SMTP, HSTS and payment sign-up. `/system/*` and production: not touched.

## Files
`reports/daily/2026-12-25/mlro-user.md`, `mlro_user_drive.py`, `mlro-user-evidence/`.

# mlro-user report, 2026-12-22

**Headline: GREEN.** master is unchanged. CSV formula injection is closed on every export I could reach: hostile customer names and assignees come out defused, on both web and mobile.

## Instructions I ran under
Routine "groAML daily: mlro-user". Local seeded instance only. No production, no /system/*, no secrets, additive-only. Report goes to branch `routine/2026-12-22-mlro-user`, never master. After delivery I stop: no polling, no CI re-checks, no reminders.

## Base
origin/master = `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged since 11-25. Highest PR ref still 468. Shortcut applied: one new workflow, formula injection in CSV exports (`csv22`, `csv22b`, logs in `mlro-user-evidence/`).

## What I did
Onboarded eight customers whose names start with `=`, `+`, `-`, `@`, tab, carriage return and space, plus a `=HYPERLINK(...)` and a DDE-style `=cmd|...` name. Exported every CSV I could find and looked for cells a spreadsheet would run.

| Step | Result |
|---|---|
| Eight hostile names onboarded | 8 of 8 accepted; stored names for tab, CR and space variants had the leading whitespace trimmed |
| Mobile `customers.csv` | 0 unescaped formula cells; `=HYPERLINK(...)` comes out as `'=HYPERLINK(...)` |
| Web `customers.csv`, `alerts.csv`, `audit/export`, `admin/feedback/export` | 0 unescaped formula cells |
| Alert assigned to `=HYPERLINK(...)`, then to ` @SUM(1)` (mobile) | accepted (free text); `alerts.csv` shows `'@SUM(1)` |
| Transaction with counterparty `=1+1` | accepted; transactions are not in any CSV export |
| Report export endpoints | XML (goAML), not CSV; not part of this check |

My first assign test used the wrong request key (`assigned_to` instead of `operator`), which silently unassigned the alert and gave an empty column. I noticed from the empty CSV cell, fixed the key and re-ran.

## Findings
- **CSV1, REFUTED.** Every export I reached escapes cells that start with `=`, `+`, `-`, `@`, tab or CR, on web and mobile. Names starting with a space or tab are trimmed on entry, so the escape check also covers them.
- **CSV2, CONFIRMED, low.** A legitimate name or reference starting with `-` or `+` (for example a reference like `-0042`) gets a leading apostrophe in the export, so it no longer matches the source value. Normal escape trade-off; the export does not say so.
- **CSV3, CONFIRMED, low (known, LV2).** The assignee is free text with no check that it is an operator. This is the same finding as LV2, and the CSV defence is what stops it being exploitable here.
- **CSV4, PLAUSIBLE, low.** The audit export puts customer-controlled names inside JSON detail text that starts with `{`, so the cell is not a formula. I did not test every audit row type.

## Still open, most important first
- High: RK1, RK2, TH1, TH4, FZ1, NT1.
- Medium: RA1, KY1, KY2, KY4, SG1, SG2, DC1, DC2, ED3, CAL1–CAL3, PO1, CH1, FZ2, MB1, AI1, AI2, LV1, TH2, TH3.
- The long standing list from earlier reports (not re-verified today).

## BLOCKED / not checked
- Opening the CSVs in Excel or LibreOffice (checked the bytes only).
- Report XML exports for injection into other systems (not a spreadsheet risk).
- Rate limiting (driver disables it), goAML XSD validation, adverse media (GDELT), tesseract OCR, SMTP, HSTS and payment sign-up. `/system/*` and production: not touched.

## Files
`reports/daily/2026-12-22/mlro-user.md`, `mlro_user_drive.py`, `mlro-user-evidence/`.

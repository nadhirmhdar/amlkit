# mlro-user report, 2026-12-28

**Headline: GREEN (low findings only).** master is unchanged. The web case-notes tab is safe against script injection, cross-firm writes and missing CSRF, but notes can be unlimited in size, added to closed customers, and cannot be corrected or withdrawn.

## Instructions I ran under
Routine "groAML daily: mlro-user". Local seeded instance only. No production, no /system/*, no secrets, additive-only. Report goes to branch `routine/2026-12-28-mlro-user`, never master. After delivery I stop: no polling, no CI re-checks, no reminders.

## Base
origin/master = `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged since 11-25. Highest PR ref still 468. Shortcut applied: one new workflow, the web case-notes tab on a customer file (`note28`, `note28b`, logs in `mlro-user-evidence/`). The mobile notes API was covered on an earlier day.

## What I did
| Step | Result |
|---|---|
| Officer adds a note | accepted, author recorded |
| `<script>` and `<img onerror>` in a note | stored; customer page shows them escaped |
| Blank note | rejected: "a case note cannot be empty" |
| 200,000-character note | accepted; the customer page grows to about 229 KB |
| Other firm's MLRO posts to our customer id | "Customer 1 not found."; nothing stored |
| Anonymous post | redirected to `/login` |
| Post without CSRF token | rejected, "Session expired ... Reload and try again."; nothing stored |
| Edit or delete route for a note | 404 (none exists) |
| Note on a closed customer | accepted ("Note added.") |
| Audit row | `case_note.add` with the note id only |
| Direct database `UPDATE` of a note | allowed (no append-only trigger) |

## Findings
- **NO1, CONFIRMED, low.** No size cap on a note (200,000 characters stored). One long paste makes the customer page heavy for everyone, and the field invites pasting whole documents.
- **NO2, CONFIRMED, low.** A mistaken note cannot be corrected, withdrawn or marked "entered in error"; the only fix is another note. That suits an evidence trail but nothing on the page tells the user their note is permanent.
- **NO3, CONFIRMED, low.** Notes can be added to a closed customer with no warning, so the file of an offboarded customer can keep changing. Related to DC4 (uploads to closed customers).
- **NO4, CONFIRMED, medium (same class as SG2).** Case notes have no append-only database trigger, unlike the audit log. A database-level change rewrites a note silently, and the audit row holds only the note id, not the text or a hash. Not reachable from the app.
- **NO5, REFUTED.** Script injection, cross-firm write, anonymous and CSRF-less posts all fail safely.

## Still open, most important first
- High: RK1, RK2, TH1, TH4, FZ1, NT1.
- Medium: RA1, KY1, KY2, KY4, SG1, SG2, DC1, DC2, ED3, CAL1–CAL3, PO1, CH1, FZ2, MB1, AI1, AI2, LV1, TH2, TH3, LK1, LK2, SL1, SL3, NO4.
- The long standing list from earlier reports (not re-verified today).

## BLOCKED / not checked
- Notes appearing in the SAR/STR export or the customer PDF (not looked at today).
- Browser-side rendering of very long notes.
- goAML XSD validation, adverse media (GDELT), tesseract OCR, SMTP, HSTS, payment sign-up, rate limiting. `/system/*` and production: not touched.

## Files
`reports/daily/2026-12-28/mlro-user.md`, `mlro_user_drive.py`, `mlro-user-evidence/`.

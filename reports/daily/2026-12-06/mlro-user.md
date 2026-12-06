# mlro-user report, 2026-12-06

**Headline: AMBER.** master is unchanged. The policy library works and is safe (roles, file checks, escaping, audited downloads), but one wrong-category upload silently retires the live AML policy, and the page records nothing a regulator asks for about a policy (approver, effective date, next review).

## Instructions I ran under
Routine "groAML daily: mlro-user". Local seeded instance only. No production access, no /system/* calls, no secrets, additive-only. The report goes to branch `routine/2026-12-06-mlro-user`, never master. After delivery I stop completely: no polling, CI re-checks or self-scheduled reminders.

## Base
origin/master = `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged since 11-25. Highest PR ref is still 468. Shortcut applied: one new workflow, the Policies page.

## What I did (driver mode `policy06`; evidence in `mlro-user-evidence/log_policy06.json`, `policies_page.html`)
I uploaded 11 documents as MLRO, then tried the page as officer and anonymously.

| Check | Result |
|---|---|
| Upload v1, v2 with the same title | versions 1 and 2; v1 shown "Archived", v2 current |
| Same title, different category | accepted as **version 3**; v1 and v2 (category AML_Policy) both shown "Archived" |
| Invalid category | rejected: "Invalid category: Bogus" |
| Empty title | 422 raw error, no friendly message |
| Text file named .pdf; executable named .pdf | both rejected by content check ("File type not allowed or unrecognised") |
| Upper-case `.PDF` | accepted |
| 500-character title | accepted, shown in full |
| Title `<script>alert(1)</script>` | stored and rendered escaped (no live tag) |
| Filename with quote and CRLF | stored percent-encoded; no header injection on download |
| Download | 200, `application/pdf`, attachment; each download writes a `policy.download` audit row (title, version) |
| Download of an id that does not exist | 404 with raw JSON `{"detail":"Policy not found: id=9999"}` |
| Officer | can list and download; upload form hidden; upload POST refused ("requires the mlro role") |
| Anonymous | 303 to /login for list and download |
| Audit | `policy.upload` and `policy.download` rows present |

## Findings
- **PO1, CONFIRMED, medium.** Versions are keyed by title only, and the newest upload retires every earlier one under that title regardless of category. A second upload titled "AML Policy" filed under "Other" (a one-click slip) became v3 and left both AML_Policy-category documents "Archived". The page now shows no current AML policy, and nothing warns before or after. Suggested fix: key versions on title plus category, or confirm before archiving.
- **PO2, PLAUSIBLE, medium.** The page records title, version, filename, uploader and upload date only. There is no approver, effective date, next-review date or "approved by senior management" marker. A UAE supervisor reviewing the AML programme normally expects approval and an annual review trail; today the MLRO would keep that elsewhere. I cannot tell from outside whether this is meant to live elsewhere.
- **PO3, CONFIRMED, low.** A missing policy id and an empty title return raw JSON or a bare 422 rather than the page with a message (the code comment acknowledges it for the first). An operator following a stale link sees an error blob.
- **PO4, CONFIRMED, low.** There is no length limit on the title, and no way to delete or correct a mistaken upload. Combined with PO1, a wrong upload is permanent (which suits an audit trail, but there is no "supersede" or "restore" path).
- **PO5, REFUTED as a defect.** Content-type checks, escaping, role gating, header safety and download auditing all work as intended.

## Open from earlier reports (not re-verified today)
UBO1b, QU1/QU2, EX1–EX3, CL1/CL2, TX1–TX3, SO1, RL1–RL3, RP1/RP2, MA1/MA2, RT1/RT2, CR1–CR3, SU1, ED1/ED2, DB1–DB3, EV1/EV2/EV4, SL1 (PLAUSIBLE), SL2, F4, TA2, TA3, E2–E5, LN1, SE2, PR5, HP2, HP5, SS2, RS1, MS2, RT4, RT5, RT6, RX1, RX2, RX4, RX6, RX8, CH1, CH3, **NT1 (high, from 12-05), NT2**, AU2, AU3.

## BLOCKED / not checked
- DOCX upload success path (only PDF used), the 10 MB limit boundary, rate limit of 10 uploads per hour (my driver disables the limiter).
- goAML XSD validation, adverse media (GDELT network), tesseract OCR success path, SMTP delivery, HSTS and payment sign-up.
- `/system/*` endpoints: not called, per the rules.

## Files
`reports/daily/2026-12-06/mlro-user.md`, `mlro_user_drive.py`, `mlro-user-evidence/`.

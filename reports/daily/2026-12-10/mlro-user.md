# mlro-user report, 2026-12-10

**Headline: AMBER.** master is unchanged. The compliance calendar cannot be used from a browser (no link in the menu, no add form, no "done" button), a deadline due today is already marked "past due", and nothing ever marks a deadline complete.

## Instructions I ran under
Routine "groAML daily: mlro-user". Local seeded instance only. No production access, no /system/* calls, no secrets, additive-only. The report goes to branch `routine/2026-12-10-mlro-user`, never master. After delivery I stop completely: no polling, CI re-checks or self-scheduled reminders.

## Base
origin/master = `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged since 11-25. Highest PR ref is still 468. Shortcut applied: one workflow, the compliance calendar (`/compliance/calendar` and the `/compliance/deadlines` API), last touched in my 11-01 report as a page load only.

## What I did (driver mode `cal10`; evidence in `mlro-user-evidence/log_cal10.json`, `calendar.html`)
I created deadlines due yesterday, today and tomorrow (annual recurrence) through the JSON API, then read the calendar page, tried edits, and tried it as officer and as a second org.

| Check | Result |
|---|---|
| Calendar page rows | yesterday: "past due"; **today: "past due"**; tomorrow: "pending" |
| Add form, "complete" or "done" control on the page | none; the page has no forms or buttons beyond the site chrome |
| Link to the calendar in the user menu | absent (Audit trail, Policies, Admin, Feedback, Freeze Obligations, Transaction rules, Ops status, What's new, About) |
| `PATCH` with `completed_at` | 200, value ignored; `completed_at` stays empty; no code path sets it |
| Impossible date (2025-02-30) | 400 with a clear message |
| Empty title on update | 200, silently ignored |
| 3,000-character title | accepted |
| HTML in title | rendered escaped |
| Officer create | allowed (officer and MLRO roles may write) |
| Org 2 list, `PATCH`, `DELETE` on org 1's deadline | no leak; 404 and 404 |
| Audit | created and deleted rows written; update rows written when a field changes |

## Findings
- **CAL1, CONFIRMED, medium.** A deadline due today is shown as "past due" from midnight, because the page compares a date string ("2026-12-10") with the current timestamp ("2026-12-10T01:40..."), and the date sorts first. An MLRO sees red on the day the filing is still on time. Suggested fix: compare dates, not timestamps.
- **CAL2, CONFIRMED, medium.** Nothing can complete a deadline: no button, the API ignores `completed_at`, and no code writes it. Every deadline therefore turns "past due" permanently and stays there, and the `recurrence` setting (monthly, quarterly, annual) never rolls to the next date. For a calendar of goAML, annual-review and licence deadlines, that makes the page noise after the first due date.
- **CAL3, CONFIRMED, medium.** The calendar has no add, edit, delete or complete controls on the page and no link in the menu. Deadlines can only be created with a JSON request carrying a CSRF header, so an MLRO using the website cannot use the feature at all. I reached it by typing the URL.
- **CAL4, CONFIRMED, low.** An update with an empty title returns success but changes nothing, and titles have no length cap.
- **CAL5, REFUTED as a defect.** Role gating, tenant isolation, date validation, escaping and audit rows work as intended.

## Still open and most important
**NT1 (high, 12-05):** an exact name plus DOB match to a UN-listed person is dropped when the declared nationality differs from the listed country. **ED3 (medium, 12-08):** customer details cannot be corrected after onboarding. **PO1 (medium, 12-06):** a wrong-category policy upload archives the live AML policy. **CH1 (medium, 12-04):** the changelog stops at 1 November 2026.

Others, not re-verified today: UBO1b, QU1/QU2, EX1–EX3, CL1/CL2, TX1–TX3, SO1, RL1–RL3, RP1/RP2, MA1/MA2, RT1/RT2, CR1–CR3, SU1, DB1–DB3, EV1/EV2/EV4, SL1 (PLAUSIBLE), SL2, F4, TA2, TA3, E2–E5, LN1, SE2, PR5, HP2, HP5, SS2, RS1, MS2, RT4–RT6, RX1, RX2, RX4, RX6, RX8, CH3, NT2, AU2, AU3, PO2–PO4, ED4, ED5, CO2.

## BLOCKED / not checked
- Reminder delivery (`reminder_days_before` is returned by the API, but I did not see an email or notification; SMTP is not configured locally).
- Rate limiting (my driver disables the limiter); goAML XSD validation; adverse media (GDELT network); tesseract OCR success path; HSTS and payment sign-up.
- `/system/*` endpoints: not called, per the rules.

## Files
`reports/daily/2026-12-10/mlro-user.md`, `mlro_user_drive.py`, `mlro-user-evidence/`.

# mlro-user report, 2026-12-12

**Headline: RED.** master is unchanged, and yesterday's FZ1 reproduces on the mobile API: an MLRO override of a staged "false positive" on a UN-list hit ends as a final `escalated` alert with no freeze obligation, and mobile has no freeze route to recover from it.

## Instructions I ran under
Routine "groAML daily: mlro-user". Local seeded instance only. No production access, no /system/* calls, no secrets, additive-only. The report goes to branch `routine/2026-12-12-mlro-user`, never master. After delivery I stop completely: no polling, CI re-checks or self-scheduled reminders.

## Base
origin/master = `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged since 11-25. Highest PR ref is still 468. Shortcut applied. Yesterday I listed the mobile API as not checked for FZ1, so today's workflow is that follow-up, which also covers the mobile alert review path I had not walked.

## What I did (driver mode `mobfz12`; evidence in `mlro-user-evidence/log_mobfz12.json`)
Same exact UN match as yesterday (name, DOB and nationality matching). The officer proposed a false-positive dismissal through `POST /api/v1/alerts/{id}/disposition`. The MLRO signed in with MFA and overrode it through `POST /api/v1/alerts/{id}/confirm` with `agree=false`.

| Step | Result |
|---|---|
| Officer proposes dismissal | 200, `pending_review`, "a second operator must confirm" |
| MLRO `GET /api/v1/review-queue` | 200 `{"customers":[]}`: it lists customers, not the alert awaiting second review |
| MLRO override | 200, "Overridden and escalated.", status `escalated`; the app re-assesses risk to `high` with `requires_edd: true` |
| MLRO re-disposes to `true_positive` or `escalated` | 400 "already has a final disposition (status=escalated). Cannot re-disposition an already-resolved alert." |
| Freeze routes in the API | web only (`/freeze-obligations/...`); none for mobile |
| Freeze obligation rows | 0 |

## Findings
- **FZ1 (high), now CONFIRMED on web and mobile.** Same behaviour, same cause (`cases/review.py` only creates a freeze obligation on `true_positive`). The response does not mention the freeze, so a mobile user is not told that none was started. One mitigation: the override does raise the customer's risk rating to high and requires EDD, so the file is flagged, but that is not a freeze or a TFS deadline.
- **MB1, CONFIRMED, medium.** The mobile "review-queue" returns customers only. An MLRO on a phone has no list of dispositions waiting for their independent review; they would have to know the alert id. Combined with FZ2 (no notification when a dismissal is staged), a staged dismissal on a sanctions hit can sit unseen on mobile.
- **MB2, REFUTED as a defect.** Mobile login with MFA, role handling, the four-eyes check (same operator refused, different operator allowed) and the override audit behave the same way as on the web.

## Still open and most important
**FZ1 (high, 12-11), NT1 (high, 12-05).** Then ED3 (medium, 12-08), CAL1–CAL3 (medium, 12-10), PO1 (medium, 12-06), CH1 (medium, 12-04), FZ2 (medium).

Others, not re-verified today: UBO1b, QU1/QU2, EX1–EX3, CL1/CL2, TX1–TX3, SO1, RL1–RL3, RP1/RP2, MA1/MA2, RT1/RT2, CR1–CR3, SU1, DB1–DB3, EV1/EV2/EV4, SL1 (PLAUSIBLE), SL2, F4, TA2, TA3, E2–E5, LN1, SE2, PR5, HP2, HP5, SS2, RS1, MS2, RT4–RT6, RX1, RX2, RX4, RX6, RX8, CH3, NT2, AU2, AU3, PO2–PO4, ED4, ED5, CO2, CAL4, FZ3.

## BLOCKED / not checked
- Mobile push or email alerts for staged dismissals (none configured locally).
- Rate limiting (my driver disables the limiter); goAML XSD validation; adverse media (GDELT network); tesseract OCR success path; HSTS and payment sign-up.
- `/system/*` endpoints: not called, per the rules.

## Files
`reports/daily/2026-12-12/mlro-user.md`, `mlro_user_drive.py`, `mlro-user-evidence/`.

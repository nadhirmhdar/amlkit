# mlro-user report, 2026-12-14

**Headline: AMBER.** master is unchanged. Deactivating an officer works cleanly (sessions end at once, their staged proposals can still be reviewed), but their open alerts stay assigned to them, unmarked, and more can still be assigned to them afterwards.

## Instructions I ran under
Routine "groAML daily: mlro-user". Local seeded instance only. No production access, no /system/* calls, no secrets, additive-only. The report goes to branch `routine/2026-12-14-mlro-user`, never master. After delivery I stop completely: no polling, CI re-checks or self-scheduled reminders.

## Base
origin/master = `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged since 11-25. Highest PR ref is still 468. Shortcut applied: one workflow, the leaver case. Earlier reports (10-11, 11-10, 11-13) covered deactivation itself; today is what happens to the work the leaver owned.

## What I did (driver mode `leaver14`; evidence in `mlro-user-evidence/log_leaver14.json`)
Two sanctions alerts were open. The MLRO assigned alert 1 to officer Omar. Omar proposed a false-positive dismissal on alert 2 (staged, waiting for a second reviewer). The MLRO then deactivated Omar.

| Step | Result |
|---|---|
| Deactivate Omar | "Operator deactivated and signed out of every session." |
| Omar's old session on `/dashboard` | 303 to /login |
| Alert queue | alert 1 still shows "Omar Officer" as assignee, with no inactive marker |
| Assign alert 1 to Omar again | accepted: "Assigned to Omar Officer." |
| Assignee choices on the queue | none offered (the assignee is typed as free text) |
| MLRO confirms Omar's staged dismissal on alert 2 | "Independent review completed."; alert becomes `false_positive` |
| Admin page | no summary of work still owned by the leaver |
| Last-MLRO guard (code) | refuses to deactivate the only active MLRO |

## Findings
- **LV1, CONFIRMED, medium.** A leaver's alerts stay assigned to them. Nothing marks the assignee as inactive, nothing lists work still owned by a deactivated operator, and the deactivate action does not offer to reassign. For the sanctions queue that means an alert can sit with someone who cannot sign in, looking owned. Suggested fix: on deactivation show the count of alerts assigned to the person and offer "unassign" or "reassign", and flag inactive assignees in the queue.
- **LV2, CONFIRMED, low.** Assignment is free text (earlier reports F9, 10-15), so the app does not stop assigning to a deactivated or non-existent operator. A pick-list of active operators would remove both problems.
- **LV3, REFUTED as a defect.** Sessions are revoked immediately, a staged proposal from a deactivated operator can still get independent review, and the last-MLRO guard works.

## Still open and most important
**FZ1 (high, 12-11/12-12), NT1 (high, 12-05).** Then ED3, CAL1–CAL3, PO1, CH1, FZ2, MB1, AI1, AI2.

Others, not re-verified today: UBO1b, QU1/QU2, EX1–EX3, CL1/CL2, TX1–TX3, SO1, RL1–RL3, RP1/RP2, MA1/MA2, RT1/RT2, CR1–CR3, SU1, DB1–DB3, EV1/EV2/EV4, SL1 (PLAUSIBLE), SL2, F4, TA2, TA3, E2–E5, LN1, SE2, PR5, HP2, HP5, SS2, RS1, MS2, RT4–RT6, RX1, RX2, RX4, RX6, RX8, CH3, NT2, AU2, AU3, PO2–PO4, ED4, ED5, CO2, CAL4, FZ3, AI3, AI4.

## BLOCKED / not checked
- Reactivation of the leaver and what happens to assignments afterwards.
- Mobile API deactivation effects (bearer token revocation was covered 11-10).
- Rate limiting (my driver disables the limiter); goAML XSD validation; adverse media (GDELT network); tesseract OCR success path; SMTP; HSTS and payment sign-up.
- `/system/*` endpoints: not called, per the rules.

## Files
`reports/daily/2026-12-14/mlro-user.md`, `mlro_user_drive.py`, `mlro-user-evidence/`.

# mlro-user report, 2026-12-11

**Headline: RED.** master is unchanged, but when an MLRO overrides an officer's "false positive" on a UN or UAE-list sanctions hit, the alert becomes a final "escalated" with no freeze obligation, no further action offered and no way to mark it a true positive.

## Instructions I ran under
Routine "groAML daily: mlro-user". Local seeded instance only. No production access, no /system/* calls, no secrets, additive-only. The report goes to branch `routine/2026-12-11-mlro-user`, never master. After delivery I stop completely: no polling, CI re-checks or self-scheduled reminders.

## Base
origin/master = `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged since 11-25. Highest PR ref is still 468. Shortcut applied: one workflow, notifications (last touched 10-15), which led to the four-eyes override path.

## What I did (driver modes `notif11`, `esc11`; evidence in `mlro-user-evidence/log_notif11.json`, `log_esc11.json`, `alerts_after_override.html`)
Officer Omar onboarded an exact match to a UN-listed person (DOB and nationality matching). He proposed "false positive, date of birth does not match". The MLRO disagreed through the independent-review form. I then tried every disposition on the alert.

| Step | Result |
|---|---|
| Officer onboards the hit | both MLROs get one "screening_match" notification; the officer gets none |
| Officer proposes a dismissal, awaiting review | **no notification** to either MLRO (rows unchanged) |
| MLRO disagrees ("Overridden and escalated.") | **no notification**; the officer is not told either |
| Alert after override | status `escalated`, reason code `other`; the only action on the card is "Assign" |
| MLRO then tries true positive, escalated, false positive | all three refused: "already has a final disposition (status=escalated). Cannot re-disposition an already-resolved alert." |
| Freeze obligations | none created; the Freeze Obligations page has nothing to act on |

Code check (`cases/review.py`): an override always sets the status to `escalated`, and `_auto_create_freeze_if_required` returns without creating anything unless the status is `true_positive`. `create_freeze_obligation` has no other caller, and no route creates one by hand.

## Findings
- **FZ1, CONFIRMED, high.** Overriding a staged "false positive" on a UN or UAE-list match is the natural way for an MLRO to say "this is the listed person". It leaves a final `escalated` alert with no freeze obligation and no tracked deadline. The UI still says "Freeze without delay", but nothing in the app starts or tracks the freeze, and nothing lets the MLRO convert the alert to a confirmed match. Under the TFS rules the 24-hour freeze and report clock should start on confirmation. Suggested fix: when an override applies to a freeze-scope hit, give the MLRO a way to confirm it as a true positive (or make the override itself a true positive) so the obligation is created, and keep `escalated` as an open, actionable state.
- **FZ2, CONFIRMED, medium.** A staged dismissal on a sanctions hit, and the MLRO's override of it, raise no notification. The only signal is the queue itself. Sanctions hits are the alerts where a day's delay matters, and the second reviewer is told only about new matches and re-screen digests (`screening_match`, `rescreen_digest`). Other kinds that would help: "review needed", "overridden", freeze due in under 6 hours, list stale.
- **FZ3, CONFIRMED, low.** Only MLROs are notified. The officer who proposed the dismissal has no bell entry telling them it was overridden.
- **FZ4, REFUTED as a defect.** Notifications reach all active MLROs of the same org, the read and read-all buttons work, and the unread count drops to 0.

## Still open and most important
**NT1 (high, 12-05):** an exact name plus DOB match to a UN-listed person is dropped when the declared nationality differs from the listed country. **ED3 (medium, 12-08), CAL1–CAL3 (medium, 12-10), PO1 (medium, 12-06), CH1 (medium, 12-04).**

Others, not re-verified today: UBO1b, QU1/QU2, EX1–EX3, CL1/CL2, TX1–TX3, SO1, RL1–RL3, RP1/RP2, MA1/MA2, RT1/RT2, CR1–CR3, SU1, DB1–DB3, EV1/EV2/EV4, SL1 (PLAUSIBLE), SL2, F4, TA2, TA3, E2–E5, LN1, SE2, PR5, HP2, HP5, SS2, RS1, MS2, RT4–RT6, RX1, RX2, RX4, RX6, RX8, CH3, NT2, AU2, AU3, PO2–PO4, ED4, ED5, CO2, CAL4.

## BLOCKED / not checked
- Email delivery of match alerts (SMTP is not configured locally).
- Whether a production MLRO has another route to confirm an escalated alert; I looked at the web UI, the form handlers and the freeze router locally, not the mobile API for this path.
- Rate limiting (my driver disables the limiter); goAML XSD validation; adverse media (GDELT network); tesseract OCR success path; HSTS and payment sign-up.
- `/system/*` endpoints: not called, per the rules.

## Files
`reports/daily/2026-12-11/mlro-user.md`, `mlro_user_drive.py`, `mlro-user-evidence/`.

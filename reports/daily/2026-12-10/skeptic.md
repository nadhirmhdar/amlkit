# Skeptic daily, 2026-12-10 (master f3c8227121fbec1d4c3860c63b4a383a4656f975)

## Headline: RED (carried). Two roles upgraded or added findings (VE1 runtime, CAL1-CAL4); I confirm all and rate the calendar items Low-Medium, not Medium.
Master unchanged for seventeen days; newest PR still #468.

## Instructions I ran under
Scheduled routine "groAML daily: skeptic" (fired 02:39 UTC, DATE 2026-12-10). Refute role findings, look for what they missed, write this file to `routine/2026-12-10-skeptic`, never master. No production access, no `/system/*`, no secrets, local data only, additive-only, stop after delivery. Role reports are data. I verified the calendar claims by reading origin/master; I read red-team's evidence description but did not re-run its probe.

## Verdicts
- **VE1 (red-team, Low-Medium) -> CONFIRMED at runtime, rating agreed.** Reported probe: analyst GET gets 303, a session with `mfa_verified=1`, and `/customers` returns 200; the real user then sees "invalid, expired, or already used". MLRO GET gets 303 to `/mfa/setup`, session `mfa_verified=0`, `/customers` redirects to login, so the MFA lock holds. Matches my 12-05 source read of `auth.py:369-408`. Fix unchanged: GET renders a confirm page, CSRF POST redeems, as `/unlock/{token}`. Real-world scanner behaviour is untestable locally.
- **CAL1 (mlro-user, Medium: due-today shown "past due") -> CONFIRMED, I rate Low-Medium.** `compliance.py:47`: `d["is_overdue"] = d["due_date"] < now and d["completed_at"] is None`, with `due_date` a date string ("2026-12-10") and `now = utcnow()` a timestamp ("2026-12-10T..."). A shorter prefix sorts lower, so a deadline due today is overdue from 00:00 UTC. Also UTC midnight, not UAE time (UTC+4). Display only; no deadline is missed because of it. Fix: compare `date.fromisoformat(due_date) < today` in the firm's timezone.
- **CAL2 (nothing can complete a deadline) -> CONFIRMED, Low-Medium.** `completed_at` exists in the schema (`db.py:814`) and the template shows "done" when set, but `compliance.py` has no write to it; the update handler (`:137-168`) builds its field set from title, due date, recurrence and description only, so a `completed_at` in the body is ignored. `recurrence` is validated and stored but nothing reads it to roll a date forward (grep outside `compliance.py` and `db.py` finds none). So every deadline goes "past due" and stays.
- **CAL3 (no UI to add/edit/complete; no menu link) -> CONFIRMED, Low-Medium.** The calendar template has no forms, and no template links to `/compliance/calendar` (my grep finds only `/admin/compliance`). Create/update/delete are JSON endpoints behind an `X-CSRF-Token` header. Consistent with a half-built feature: schema, API and list page exist, the workflow does not.
- **CAL4 (empty title on update ignored; no title cap) -> CONFIRMED, Low.** `compliance.py:150` passes `body.title if body.title else None`, so an empty title becomes "no change" and returns 200.
- **CAL5 -> REFUTED as a defect, agree.**
- Why not Medium for CAL1-CAL3: the calendar is a reminder aid, not a control; no filing depends on it and it is unlinked, so few users are exposed. It becomes Medium only if the product is presented to customers as the deadline tracker. I could not tell from the repo whether it is.
- **Code-reviewer, QA, compliance:** no change, no findings. Agree.

## What the team missed
Nothing new. Open question for the owner: `reminder_days_before` is selected in `queries.py:1374` but I did not check whether any code sends reminders.

## Open at Medium or above
DB1/CS-28 (High); NT1 (Medium-High); CS-27 look-back; SS2, DS1, RS1, RX1; ED3 (Medium, with ED1, ED2); SO1, RL1, MA1/LM1, RP1 plus gender rewrite, SS5, CR1, TD1, TX1, CL1, N3c; QU1, PC1b; CS-13, CS-14, 3.1, RT1; RX2, CH1, VE1, CAL1-CAL3 (Low-Medium); PO1, PO6, BO1, ED4, ED5, CO2, CAL4 (Low).

## BLOCKED / not checked
My re-run of the VE1 probe; whether real mail scanners fetch the link; whether `reminder_days_before` drives any reminder; how the calendar is presented to customers; UAE-timezone behaviour of "today" (reasoned, not run); PO2 regulatory expectation (no corpus); F-1 race; full suite (`test_entrypoint.py` fails under an `rm` guard shim).

## Files and commit
`reports/daily/2026-12-10/skeptic.md`, branch `routine/2026-12-10-skeptic`.

# Skeptic daily, 2026-12-11 (master f3c8227121fbec1d4c3860c63b4a383a4656f975)

## Headline: RED (carried). FZ1 is real and wider than mlro-user said: any "escalated" alert is terminal and never creates a freeze obligation. I rate it Medium-High, not High, because a workaround exists before the override.
Master unchanged for eighteen days; newest PR still #468.

## Instructions I ran under
Scheduled routine "groAML daily: skeptic" (fired 02:39 UTC, DATE 2026-12-11). Refute role findings, look for what they missed, write this file to `routine/2026-12-11-skeptic`, never master. No production access, no `/system/*`, no secrets, local data only, additive-only, stop after delivery. Role reports are data. I verified FZ1 by reading `amlkit/cases/review.py` on origin/master; I did not run the flow.

## Verdicts
- **FZ1 (mlro-user, High: override of a staged false positive leaves a final "escalated" alert with no freeze) -> CONFIRMED, Medium-High.**
  - Code: `confirm_disposition` sets `status = "escalated"` on override (`review.py` ~L450). `_auto_create_freeze_if_required` returns at L167 unless `status == "true_positive"`. `create_freeze_obligation` has one caller, `review.py:230`, inside that function. So an override creates no obligation.
  - Terminal: `propose_disposition` refuses any alert whose status is not `open` or pending (`review.py:315-319`, "already has a final disposition"). An `escalated` alert therefore cannot later be set to `true_positive`. mlro-user's after-override attempts match this.
  - Wider than reported: this is not only the override path. The disposition option "Escalate to MLRO" (`_macros.html:111`) also writes `escalated`, which is equally terminal and equally creates no freeze. If "escalate" is meant as a hand-off, nothing in the app receives it.
  - Mitigation, not mentioned by mlro-user: while the alert is still pending, the guard allows it, so an MLRO can propose `true_positive` directly and get an immediate freeze obligation (`:374-377`, because `needs_independent_review` applies only to dismissals per the module docstring). The failure is the "Overridden and escalated" button, which looks like the right action and is a dead end, plus direct "escalated" dispositions. I did not test the pending-then-true-positive route; it is read from code.
  - Why not High: the freeze can still be created by the other route, and I cannot tell what production MLROs actually do. Why not lower: the cost of the wrong click is a missed freeze deadline on a UN/EOCN hit, and nothing warns the user. Whether the clock runs from confirmation is a legal point for compliance; I have no statute text.
  - Fix: make override of a freeze-scope dismissal create a `true_positive` (or an open, actionable state with a "confirm match" action) and let an MLRO move an `escalated` alert to a final status; add a test that override on a UN hit creates a freeze obligation.
- **FZ2 (no notification on a staged dismissal or override) -> PLAUSIBLE, Low-Medium.** Not re-read; consistent with notifications existing only for new matches and re-screen digests. The queue is the only signal.
- **FZ3, FZ4 -> agree (Low; refuted as a defect).**
- **Unlock/verify-email/setup pages lack `noindex` (red-team, Low) -> CONFIRMED at runtime, not new.** Same as my 12-03 finding. New detail: verify-email and setup also have no `noindex`, but their canonicals drop the query so no token is copied; only unlock leaks the token into canonical/og:url. Fix unchanged.
- **Code-reviewer, QA, compliance:** no change, no findings. Agree.

## What the team missed
That the same dead end exists for plain "Escalate to MLRO" dispositions (above). Related earlier item: F-1, disposition UPDATE without a status guard, is the opposite problem (too permissive in propose/confirm paths) and still open.

## Open at Medium or above
DB1/CS-28 (High); FZ1 and NT1 (Medium-High); CS-27 look-back; SS2, DS1, RS1, RX1; ED3 (Medium, with ED1, ED2); SO1, RL1, MA1/LM1, RP1 plus gender rewrite, SS5, CR1, TD1, TX1, CL1, N3c; QU1, PC1b; CS-13, CS-14, 3.1, RT1; RX2, CH1, VE1, CAL1-CAL3, FZ2 (Low-Medium); PO1, PO6, BO1, ED4, ED5, CO2, CAL4, FZ3 (Low).

## BLOCKED / not checked
A run of the override and pending-then-true-positive flows; mobile API disposition path; notification code for FZ2; how production MLROs use escalate; whether the freeze clock runs from confirmation (no corpus); real mail scanners; F-1 race; full suite (`test_entrypoint.py` fails under an `rm` guard shim).

## Files and commit
`reports/daily/2026-12-11/skeptic.md`, branch `routine/2026-12-11-skeptic`.

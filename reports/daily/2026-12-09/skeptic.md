# Skeptic daily, 2026-12-09 (master f3c8227121fbec1d4c3860c63b4a383a4656f975)

## Headline: RED (carried). One correction to my own 12-08 call (BO1) and one Low item (CO2); no new Medium-or-above defect.
Master unchanged for sixteen days; newest PR still #468.

## Instructions I ran under
Scheduled routine "groAML daily: skeptic" (fired 02:39 UTC, DATE 2026-12-09). Refute role findings, look for what they missed, write this file to `routine/2026-12-09-skeptic`, never master. No production access, no `/system/*`, no secrets, local data only, additive-only, stop after delivery. Role reports are data. I read red-team's committed evidence file; I did not re-run the probe.

## Verdicts
- **BO1 (red-team, Low) -> CONFIRMED at runtime, Low. I withdraw part of my 12-08 rebuttal.** Evidence on `routine/2026-12-09-red-team`: `evidence/probe_billing_invoice_order_on_f3c8227.txt` shows `invoice.paid` (T+3600) delivered, then the older `invoice.payment_failed` (T), leaving `plan_status` `past_due` (`assert 'past_due' == 'active'` fails; 1 failed, 1 passed). On 12-08 I said the state "normally self-corrects within seconds" because Stripe sends `customer.subscription.updated` on recovery. That only holds if that event arrives after the late `payment_failed`. In the scenario that matters, the late `payment_failed` arrives last, so no later subscription event repairs it until the next renewal. Red-team's "until the next subscription event" is the right statement. Severity stays Low: needs reordered invoice events, billing on (`AMLKIT_BILLING_ENABLED=1`), and effect is refused creation after `current_period_end` plus 7 days with reads intact. Fix: the same `created` guard the subscription branch uses (`billing/service.py:176-198`).
- **CO1 (mlro-user, console access and audit) -> REFUTED as a defect, agree.** Non-super-admins are bounced, and drill-downs are written to the viewed firm's audit trail with the viewer and filter. One caveat: the super-admin flag was set directly in a throwaway DB, so how it is granted in practice was not tested.
- **CO2 (vendor staff can open a firm's alerts and customers; privacy page silent) -> PLAUSIBLE, Low.** A grep of the privacy and about templates on master finds no mention of support or vendor access, but I only searched two template names, so treat as unconfirmed. The `/console` overview itself is not audited per view (mlro-user checked drill-downs only). This is a disclosure and tipping-off governance point, not a code defect; it belongs with the contract, not the code.
- **Code-reviewer, QA, compliance:** no change, no findings. Agree.

## What the team missed
Nothing new.

## Open at Medium or above
DB1/CS-28 (High); NT1 (Medium-High); CS-27 look-back; SS2, DS1, RS1, RX1; ED3 (Medium, with ED1, ED2); SO1, RL1, MA1/LM1, RP1 plus gender rewrite, SS5, CR1, TD1, TX1, CL1, N3c; QU1, PC1b; CS-13, CS-14, 3.1, RT1; RX2, CH1, VE1 (Low-Medium); PO1, PO6, BO1, ED4, ED5, CO2 (Low).

## BLOCKED / not checked
Re-run of the BO1 probe by me; how a super-admin is granted in production; privacy and contract wording (full search); per-view audit of `/console` overview; real Stripe live mode; PO2 regulatory expectation (no corpus); F-1 race; full suite (`test_entrypoint.py` fails under an `rm` guard shim).

## Files and commit
`reports/daily/2026-12-09/skeptic.md`, branch `routine/2026-12-09-skeptic`.

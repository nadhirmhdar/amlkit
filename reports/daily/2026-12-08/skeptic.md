# Skeptic daily, 2026-12-08 (master f3c8227121fbec1d4c3860c63b4a383a4656f975)

## Headline: RED (carried). Two new items: ED3 (no way to correct a customer's identity details, Medium) and BO1 (Stripe invoice-event ordering, Low).
Master unchanged for fifteen days; newest PR still #468.

## Instructions I ran under
Scheduled routine "groAML daily: skeptic" (fired 02:39 UTC, DATE 2026-12-08). Refute role findings, look for what they missed, write this file to `routine/2026-12-08-skeptic`, never master. No production access, no `/system/*`, no secrets, local data only, additive-only, stop after delivery. Role reports are data. Source read of origin/master only; nothing executed.

## Verdicts
- **ED3 (mlro-user, Medium: no way to correct identity details after onboarding) -> CONFIRMED, Medium.** I grepped origin/master: the customer routes are close, reactivate, periodic-review, notes, transactions, UBO, adverse-media, signatures (web `customers.py:555-639`, `alerts.py:51`, `reports.py:42`, `ubo.py:38`, `screening.py:119`; mobile `mobile.py:794-1301`). The only customer write that is not one of those is the mobile `PATCH /customers/{id}/risk-factors`, which carries risk inputs, not identity. There is no `UPDATE customers SET full_name/birth_date/nationality` anywhere in `amlkit/`; the one identity write is the UAE PASS backfill of empty fields (CLAUDE.md). So a typo in name or DOB is screened as typed, stays on the file, and the fix is a second record. The silent part is the screening quality: a misspelt name can miss a hit with no signal. Same defect family as "no correction path". Fix: MLRO-only "correct details" action with reason, old/new audit row and an automatic rescreen; pair it with a duplicate warning.
- **ED4 (no "entered in error" close reason) -> CONFIRMED, Low.** Not independently re-read; it follows from ED3 and retention (10 years from exit).
- **ED5 (no duplicate warning on same name+DOB under a new reference) -> CONFIRMED by report, Low.** Reference uniqueness is the only guard.
- **BO1 (red-team, Low: invoice events not order-guarded) -> CONFIRMED by reading, Low; red-team's impact overstated.** `billing/service.py:176-198`: `invoice.payment_failed` sets `past_due` unconditionally; `invoice.paid` only revives `past_due`/`unpaid`; neither checks `billing_last_event_created`, which only the subscription branch (`:155-172`) uses. A reversed `paid` then `payment_failed` leaves a paid org `past_due`. Overstated: Stripe also emits `customer.subscription.updated` when status flips back to active, and that event is order-guarded and applies, so the wrong state normally self-corrects within seconds, not "a year" on an annual plan. It stays wrong only if that event is also reordered or lost. Billing is off by default; effect is a refused create-operator/customer after the grace period with reads intact. Fix: apply the same `created` guard to invoice events. Not reproduced.
- **Same-second subscription events (red-team, informational) -> agree.**
- **Code-reviewer, QA, compliance:** no change, no findings. Agree.

## What the team missed
Nothing new beyond the above.

## Open at Medium or above
DB1/CS-28 (High); NT1 (Medium-High); CS-27 look-back; SS2, DS1, RS1, RX1; ED3 (Medium; with ED1, ED2); SO1, RL1, MA1/LM1, RP1 plus gender rewrite, SS5, CR1, TD1, TX1, CL1, N3c; QU1, PC1b; CS-13, CS-14, 3.1, RT1; RX2, CH1, VE1 (Low-Medium); PO1, PO6, BO1, ED4, ED5 (Low).

## BLOCKED / not checked
Runtime repro of ED3/BO1 (no venv); a signed-webhook replay for BO1; ED4 exit-reason list not re-read; UAE PASS backfill path; real Stripe live mode; PO2 regulatory expectation (no corpus); F-1 race; full suite (`test_entrypoint.py` fails under an `rm` guard shim).

## Files and commit
`reports/daily/2026-12-08/skeptic.md`, branch `routine/2026-12-08-skeptic`.

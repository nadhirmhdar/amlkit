# Red team daily, 2026-12-08 (short: master unchanged)

## Instructions I ran under
Daily routine message (DATE 2026-12-08; shortcut applies when master is unchanged: probe one not-checked area, keep short; local only; push to `routine/2026-12-08-red-team`, never master; final reply = this report). Standing rules win: no production, no /system/*, no secrets, additive only, stop after delivery. GitHub state read with `git ls-remote` only. No venv in this container, so this is a source read of origin/master; nothing was executed.

## Headline: **AMBER (one new low finding, billing is off by default)**. Master is unchanged; Stripe invoice webhooks skip the out-of-order guard that subscription events have.

Master: `f3c8227121fbec1d4c3860c63b4a383a4656f975` (same as 2026-11-24 to 12-07). Newest PR still #468; none opened or merged since.

## What I did
Took "Stripe live-mode paths" from the carried list and read `amlkit/billing/service.py` (`_process`, `apply_subscription`) on origin/master, looking at webhook ordering, replay and cross-subscription handling. No probe, no evidence file.

## Findings
- **Subscription events out of order (REFUTED):** `customer.subscription.created/updated/deleted` are compared with `billing_last_event_created` (L-106); an older event is stored but not applied, and an event for a subscription id other than the held one is ignored unless it is a `created`.
- **BO1 (PLAUSIBLE, low): invoice events are not order-guarded.** `invoice.payment_failed` writes `plan_status='past_due'` unconditionally and `invoice.paid` only revives `past_due`/`unpaid`. If a retry succeeds and Stripe delivers `invoice.paid` before the earlier `invoice.payment_failed`, the org ends `past_due` although the invoice is paid. Only the next subscription event corrects it (`apply_subscription` derives status from the subscription), which on an annual plan may be a year away. After `current_period_end` plus the 7-day grace, creation of operators and customers is refused with a pointer to `/billing`; reads keep working. Conditions: out-of-order delivery of two invoice events, billing switched on. Held fix: `scripts/proposals/2026-12-08-billing-invoice-order.md` (same ordering guard, or re-fetch the subscription).
- **Same-second events (informational):** the guard is `created < last`, so two subscription events with the same `created` second apply in arrival order. Stripe seconds-resolution makes this possible but rare.
- **`checkout.session.completed` (REFUTED):** it only fills customer/subscription ids and clears `pending_payment` when a valid tier is in metadata; an unknown tier or missing subscription changes nothing.

## BLOCKED / not checked
- Runtime test of BO1 (no venv; would be a reversed-order `paid`/`payment_failed` replay with locally signed webhooks, as `tests/test_billing.py` does).
- Real Stripe live-mode behaviour (no keys, standing rule); a real proxy chain; real UAE PASS responses.
- The `/system/grant-trial` route over HTTP (standing rule).
- PC1/PC1b and VE1 still open (see 2026-11-23, 2026-12-05).

## Files / commit
`reports/daily/2026-12-08/red-team.md`, `scripts/proposals/2026-12-08-billing-invoice-order.md`. Branch `routine/2026-12-08-red-team` (built on the 2026-12-07 branch; no application code touched). Commit SHA: see final reply.

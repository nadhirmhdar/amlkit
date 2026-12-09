# Red team daily, 2026-12-09 (short: master unchanged)

## Instructions I ran under
Daily routine message (DATE 2026-12-09; shortcut applies when master is unchanged: probe one not-checked area, keep short; local only; push to `routine/2026-12-09-red-team`, never master; final reply = this report). Standing rules win: no production, no /system/*, no secrets, additive only, stop after delivery. GitHub state read with `git ls-remote` only. I rebuilt a Python venv from `requirements.txt` plus pytest in the session scratch directory (the old one was lost with the previous container) and ran against a throwaway worktree of origin/master; the worktree is removed.

## Headline: **AMBER**. Master is unchanged; yesterday's billing finding BO1 is now reproduced at runtime: a late `invoice.payment_failed` leaves a paid org `past_due`.

Master: `f3c8227121fbec1d4c3860c63b4a383a4656f975` (same as 2026-11-24 to 12-08). Newest PR still #468; none opened or merged since.

## What I did
Upgraded BO1 from "PLAUSIBLE, source read" to a runtime check. `repro_redteam/probe_billing_invoice_order.py` (two tests reusing the `client`/`stripe_env` fixtures and signed-webhook helpers from `tests/test_billing.py`; copied into the worktree's `tests/` as a scratch file, never into this branch's application code): an org `active` on `sub_1`; `invoice.paid` (created T+3600) is delivered first, then the older `invoice.payment_failed` (created T). Evidence: `evidence/probe_billing_invoice_order_on_f3c8227.txt`.

## Findings
- **BO1 (CONFIRMED at runtime, low; billing off by default):** after the reversed delivery `plan_status` is `past_due` although the later event is a successful payment. The assertion that it should still be `active` fails (`'past_due' == 'active'`).
- **Recovery (CONFIRMED):** a subsequent `customer.subscription.updated` with `status=active` returns the org to `active`, so the damage lasts only until the next subscription event (potentially a year on an annual plan). Until then, after `current_period_end` plus the 7-day grace, creating operators and customers is refused with a pointer to `/billing`; reads still work.
- **Scope:** needs out-of-order delivery of two invoice events and billing switched on (`AMLKIT_BILLING_ENABLED=1`). Held fix unchanged: `scripts/proposals/2026-12-08-billing-invoice-order.md`.

## BLOCKED / not checked
- Real Stripe live-mode behaviour (no keys, standing rule); a real proxy chain; real UAE PASS responses.
- The `/system/grant-trial` route over HTTP (standing rule).
- PC1/PC1b and VE1 still open (see 2026-11-23, 2026-12-05).

## Files / commit
`repro_redteam/probe_billing_invoice_order.py`, `reports/daily/2026-12-09/`. Branch `routine/2026-12-09-red-team` (built on the 2026-12-08 branch; no application code touched). Commit SHA: see final reply.

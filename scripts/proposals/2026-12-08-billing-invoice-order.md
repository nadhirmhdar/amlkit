# 2026-12-08 HELD proposal (not applied; no application code edited)
## BO1: invoice events bypass the L-106 ordering guard
In `amlkit/billing/service.py::_process`, apply the same `billing_last_event_created` check to `invoice.payment_failed` / `invoice.paid` (skip when `created < last`), and update the marker when applied. Alternative: on `invoice.payment_failed`, re-fetch the subscription (`stripe_client.retrieve_subscription`) and derive `plan_status` from it instead of writing `past_due` directly. Add a test that delivers `paid` then `payment_failed` (reverse order) and expects `active`.

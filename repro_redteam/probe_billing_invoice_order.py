"""Red-team 2026-12-09: BO1 runtime check. Replays invoice.payment_failed AFTER a later invoice.paid (reverse delivery order) with locally signed webhooks, reusing tests/test_billing.py helpers. Copy this file into a checkout of origin/master's tests/ dir and run with pytest; it is NOT run from this branch (no application code here). LOCAL ONLY."""
import time
import pytest
from test_billing import client, stripe_env, _set_org, _org, _post_webhook, _sub_event  # noqa: F401

def _inv(eid, etype, created):
    return {"id": eid, "type": etype, "created": created, "data": {"object": {"id": "in_1", "customer": "cus_1", "subscription": "sub_1"}}}

def test_reverse_delivery_leaves_org_past_due(client, stripe_env):
    now = int(time.time())
    _set_org(plan="starter", plan_status="active", billing_customer_id="cus_1", billing_subscription_id="sub_1")
    # Stripe order of occurrence: failed at T, retry paid at T+3600. Delivery order reversed:
    _post_webhook(client, _inv("evt_paid", "invoice.paid", now + 3600))
    print("after paid (newer) :", _org()["plan_status"])
    _post_webhook(client, _inv("evt_failed", "invoice.payment_failed", now))
    print("after failed (older):", _org()["plan_status"])
    assert _org()["plan_status"] == "active", "BO1 confirmed: an older payment_failed delivered late leaves the org past_due"

def test_subscription_event_corrects_it(client, stripe_env):
    now = int(time.time())
    _set_org(plan="starter", plan_status="active", billing_customer_id="cus_1", billing_subscription_id="sub_1")
    _post_webhook(client, _inv("evt_paid", "invoice.paid", now + 3600))
    _post_webhook(client, _inv("evt_failed", "invoice.payment_failed", now))
    print("stuck at:", _org()["plan_status"])
    _post_webhook(client, _sub_event("evt_sub", status="active", sub="sub_1", customer="cus_1"))
    print("after next subscription.updated(active):", _org()["plan_status"])
    assert _org()["plan_status"] == "active"

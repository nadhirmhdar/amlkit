"""BO1 repro (lead, 2026-12-08): Stripe invoice events skip the order guard.

Temp SQLite only, no network, no secrets. Calls billing.service.handle_event
directly with a reversed pair: invoice.paid (created=T+60) then the older
invoice.payment_failed (created=T). Exit 0 = defect present (paid org ends
past_due); exit 1 = guarded.  Run: PYTHONPATH=. python repro_lead/<this>.py
"""
import os, sys, tempfile

tmp = tempfile.mkdtemp()
os.environ["AMLKIT_DB"] = os.path.join(tmp, "bo1.db")
from amlkit import db  # noqa: E402
from amlkit.billing import service  # noqa: E402
from amlkit.billing.stripe_client import StripeConfig  # noqa: E402

conn = db.connect(os.environ["AMLKIT_DB"])
conn.execute("INSERT INTO organizations(name, slug, created_at) VALUES ('BO1 test org', 'bo1-test', '2026-12-08T00:00:00Z')")
org_id = conn.execute("SELECT id FROM organizations").fetchone()[0]
conn.execute("UPDATE organizations SET billing_customer_id='cus_1', billing_subscription_id='sub_1',"
             " plan='professional', plan_status='past_due', billing_last_event_created=? WHERE id=?",
             (1_000, org_id))
conn.commit()
cfg = StripeConfig(secret_key="sk_test_dummy", webhook_secret="whsec_dummy", prices={})
T = 2_000
inv = {"object": "invoice", "id": "in_1", "customer": "cus_1", "subscription": "sub_1"}
for eid, etype, created in (("evt_paid", "invoice.paid", T + 60),
                            ("evt_failed", "invoice.payment_failed", T)):
    r = service.handle_event(conn, {"id": eid, "type": etype, "created": created,
                                    "data": {"object": dict(inv)}}, cfg)
    conn.commit()
    st = conn.execute("SELECT plan_status FROM organizations WHERE id=?", (org_id,)).fetchone()[0]
    print(f"{etype} (created={created}) -> {r}; plan_status={st}")
final = conn.execute("SELECT plan_status FROM organizations WHERE id=?", (org_id,)).fetchone()[0]
print(f"BO1_reproduced={final == 'past_due'} final_status={final}")
sys.exit(0 if final == "past_due" else 1)

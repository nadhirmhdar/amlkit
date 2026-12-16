"""Lead repro (2026-12-16): KY2/KY3 -- a closed KYT transaction alert can be
re-dispositioned (true_positive -> false_positive) by the same officer; the
alert row keeps only the last decision; true_positive needs no note.

Runtime, scratch SQLite DB, synthetic data, no network, no /system/* calls.
Drives the real mobile route POST /api/v1/transaction-alerts/{id}/disposition
with an officer bearer session. Exits 0 when the defect reproduces, 1 when fixed.

Run: PATH=/usr/local/bin:/usr/bin:/bin PYTHONPATH=. python repro_lead/ky2_kyt_alert_redisposition_2026_12_16.py
"""
import logging
import os
import sys
import tempfile
from pathlib import Path

logging.disable(logging.CRITICAL)
db = Path(tempfile.mkdtemp()) / "ky2.db"
os.environ["AMLKIT_DB"] = str(db)
os.environ.pop("AMLKIT_SINGLE_OPERATOR_MODE", None)

from fastapi.testclient import TestClient  # noqa: E402

from amlkit import auth  # noqa: E402
from amlkit.api.app import app, limiter  # noqa: E402
from amlkit.cases.manager import onboard, record_transaction  # noqa: E402
from amlkit.cases.operators import grant_trial, provision_operator  # noqa: E402
from amlkit.db import connect  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tests"))
from conftest import seed_fresh_dataset  # noqa: E402  (repo's own test helper)

conn = connect(str(db))
seed_fresh_dataset(conn)
org = grant_trial(conn, org_name="Org KY2", operator_name="Mona MLRO",
                  email="mona@ky2.test", password="Str0ng!Passw0rd-m", days=30)
slug = conn.execute("SELECT slug FROM organizations WHERE id=?", (org["org_id"],)).fetchone()[0]
off = provision_operator(conn, "Omar Officer", "omar@ky2.test", "Str0ng!Passw0rd-o",
                         "officer", org_slug=slug)
omar_id = off.get("operator_id") or off.get("id")
conn.commit()
res = onboard(conn, org_id=org["org_id"], reference="KY2-1", full_name="Zed Synthetic Testperson",
              actor="Mona MLRO")
cust_id = getattr(res, "customer_id", res)
_, trig = record_transaction(conn, cust_id, org["org_id"], direction="in", method="cash",
                             amount=70000, actor="Omar Officer")
conn.commit()
alert_id = conn.execute("SELECT id FROM transaction_alerts WHERE org_id=? ORDER BY id LIMIT 1",
                        (org["org_id"],)).fetchone()[0]
print("triggered:", [t.rule_key for t in trig], "alert_id", alert_id)

limiter.reset()
tok = auth.create_session(conn, omar_id, org["org_id"])
conn.commit()
c = TestClient(app, raise_server_exceptions=False)
h = {"Authorization": f"Bearer {tok}"}
url = f"/api/v1/transaction-alerts/{alert_id}/disposition"
r1 = c.post(url, json={"status": "true_positive", "note": ""}, headers=h)
print("officer TP, empty note:", r1.status_code, r1.text)
r2 = c.post(url, json={"status": "false_positive", "note": "Seen receipt, fine."}, headers=h)
print("same officer flips closed TP -> FP:", r2.status_code, r2.text)
row = conn.execute("SELECT status, disposition, dispositioned_by FROM transaction_alerts WHERE id=?",
                   (alert_id,)).fetchone()
print("alert row now:", tuple(row))
n = conn.execute("SELECT COUNT(*) FROM audit_log WHERE action='transaction_alert.disposition' "
                 "AND object_id=?", (str(alert_id),)).fetchone()[0]
print("audit rows:", n)
ok = r1.status_code == 200 and r2.status_code == 200 and row[0] == "false_positive"
print(f"KY2_reproduced={ok}")
sys.exit(0 if ok else 1)

"""RX1/RX2 over HTTP (mobile API), lead 2026-12-01.

Registers a throwaway org on a scratch DB, onboards one customer through
POST /api/v1/customers, closes it with cases.manager.close_relationship, then
POSTs a transaction dated 2099-01-01 to /api/v1/customers/{id}/transactions.

Exit 0 = defect reproduces (HTTP 200 on a CLOSED customer and retention_until
moves to 2109-01-01). Exit 1 = fixed (request refused, or retention unchanged).
Local only: TestClient, no network, no /system/* call.
"""
import os, sys, tempfile, sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tests"))
tmp = Path(tempfile.mkdtemp())
os.environ["AMLKIT_DB"] = str(tmp / "t.db")
os.environ["AMLKIT_REGISTRATION_INVITE_CODE"] = "test-invite"
os.environ.pop("AMLKIT_SINGLE_OPERATOR_MODE", None)

from test_api import _seed_sanctions_data  # noqa: E402
_seed_sanctions_data(Path(os.environ["AMLKIT_DB"]))
from fastapi.testclient import TestClient
from amlkit.api.app import app  # noqa: E402
app.state.limiter.enabled = False
from conftest import unlock_mobile_mfa  # noqa: E402
from amlkit import db as dbm
from amlkit.cases.manager import close_relationship

c = TestClient(app)
r = c.post("/api/v1/auth/register-organization", json={
    "org_name": "Lead Repro Firm", "name": "lead", "email": "lead@example.test",
    "password": "A-strong-password-1", "invite_code": "test-invite"})
assert r.status_code == 200, r.text
r2 = c.post("/api/v1/auth/verify-email", json={"token": r.json()["dev_verification_token"]})
token = r2.json()["token"]; unlock_mobile_mfa(c, token)
h = {"Authorization": f"Bearer {token}"}
r = c.post("/api/v1/customers", headers=h, json={
    "reference": "C-RX1", "full_name": "Fatima Al Zaabi", "customer_type": "natural",
    "nationality": "ae", "jurisdiction_tier": "standard", "sector": "other",
    "delivery_channel": "face_to_face", "cash_level": "non_cash"})
assert r.status_code == 200, r.text
cid = r.json()["customer_id"]
conn = dbm.connect(os.environ["AMLKIT_DB"])
org_id, before = conn.execute("SELECT org_id, retention_until FROM customers WHERE id=?", (cid,)).fetchone()
close_relationship(conn, cid, org_id, reason="customer_request", actor="lead")
status = conn.execute("SELECT status FROM customers WHERE id=?", (cid,)).fetchone()[0]
r = c.post(f"/api/v1/customers/{cid}/transactions", headers=h, json={
    "direction": "in", "method": "cash", "amount": 100, "currency": "AED",
    "occurred_at": "2099-01-01"})
after = conn.execute("SELECT retention_until FROM customers WHERE id=?", (cid,)).fetchone()[0]
print(f"status_before_txn={status} http={r.status_code} body={r.text[:120]}")
print(f"retention_until before={before} after={after}")
sys.exit(0 if r.status_code == 200 and status == "closed" and (after or "").startswith("2109") else 1)

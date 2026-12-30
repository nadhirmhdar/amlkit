"""UM1, UM2, UM4 (2026-12-30): mobile UBO validation, run through the real app.

UM1: POST /api/v1/customers/{id}/ubo with raw JSON `"ownership_pct": NaN`
     returns 500 instead of 422 (validator rejects, default
     RequestValidationError handler cannot JSON-encode the NaN input).
UM2: a 10,000-character UBO name is accepted (200).
UM4: a UBO can be added to a natural-person customer (200).
Probe (not a claim): the same NaN on the mobile transaction amount, which
record_transaction guards with math.isfinite.

Exits 0 when UM1, UM2 and UM4 all reproduce. Local temp DB only, no network.
Run from the repo root: PYTHONPATH=. python repro_lead/um_mobile_ubo_validation_2026_12_30.py
"""
import os, sys, tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root), str(root / "tests")]
tmp = Path(tempfile.mkdtemp())
os.environ["AMLKIT_DB"] = str(tmp / "t.db")
os.environ["AMLKIT_REGISTRATION_INVITE_CODE"] = "test-invite"
os.environ.pop("AMLKIT_SINGLE_OPERATOR_MODE", None)

from tests.test_api import _seed_sanctions_data  # noqa: E402
_seed_sanctions_data(tmp / "t.db")
from fastapi.testclient import TestClient  # noqa: E402
from amlkit.api.app import app, limiter  # noqa: E402
from conftest import unlock_mobile_mfa  # noqa: E402
limiter.enabled = False

c = TestClient(app, raise_server_exceptions=False)
r = c.post("/api/v1/auth/register-organization", json={
    "org_name": "Repro Firm", "name": "alice", "email": "alice@repro.ae",
    "password": "A-strong-password-1", "invite_code": "test-invite"})
tok = c.post("/api/v1/auth/verify-email", json={"token": r.json()["dev_verification_token"]}).json()["token"]
unlock_mobile_mfa(c, tok)
H = {"Authorization": f"Bearer {tok}"}

def cust(ref, name, ctype):
    body = {"reference": ref, "full_name": name, "customer_type": ctype, "nationality": "ae",
            "jurisdiction_tier": "standard", "sector": "other",
            "delivery_channel": "face_to_face", "cash_level": "non_cash"}
    if ctype == "legal":
        body["structure"] = "mainland_llc"
    rr = c.post("/api/v1/customers", headers=H, json=body)
    assert rr.status_code == 200, rr.text
    return rr.json()["customer_id"]

legal = cust("L-1", "Gulf Trading LLC", "legal")
natural = cust("N-1", "Fatima Al Zaabi", "natural")
raw = {**H, "Content-Type": "application/json"}

r1 = c.post(f"/api/v1/customers/{legal}/ubo", headers=raw,
            content='{"person_name": "Nan Owner", "ownership_pct": NaN}')
r1b = c.post(f"/api/v1/customers/{legal}/ubo", headers=raw,
             content='{"person_name": "Big Owner", "ownership_pct": 101}')
print("UM1 NaN ownership_pct ->", r1.status_code, "| control 101 ->", r1b.status_code)
r2 = c.post(f"/api/v1/customers/{legal}/ubo", headers=H,
            json={"person_name": "X" * 10000, "ownership_pct": 10})
print("UM2 10,000-char name ->", r2.status_code)
r4 = c.post(f"/api/v1/customers/{natural}/ubo", headers=H,
            json={"person_name": "Owner Of A Person", "ownership_pct": 50})
print("UM4 UBO on natural-person customer ->", r4.status_code)
rt = c.post(f"/api/v1/customers/{legal}/transactions", headers=raw,
            content='{"direction": "in", "method": "cash", "amount": NaN}')
print("probe NaN transaction amount ->", rt.status_code, rt.text[:120])

um1 = r1.status_code == 500 and r1b.status_code == 422
um2 = r2.status_code == 200
um4 = r4.status_code == 200
print(f"UM1={um1} UM2={um2} UM4={um4} reproduced={um1 and um2 and um4}")
sys.exit(0 if (um1 and um2 and um4) else 1)

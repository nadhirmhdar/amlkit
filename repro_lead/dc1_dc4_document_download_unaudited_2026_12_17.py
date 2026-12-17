"""Lead repro (2026-12-17): DC1/DC4 -- customer documents on the mobile API.

DC1: GET /api/v1/customers/{id}/documents/{doc_id} returns the file but writes
     no audit_log row (upload does write `document.upload`).
DC4: a document can still be uploaded after the relationship is closed.

Runtime, scratch SQLite DB (documents stored next to it), synthetic data, no
network, no /system/* calls. Officer bearer session on the real mobile routes.
Exits 0 when DC1 reproduces (DC4 is reported alongside), 1 when fixed.

Run: PATH=/usr/local/bin:/usr/bin:/bin PYTHONPATH=. python repro_lead/dc1_dc4_document_download_unaudited_2026_12_17.py
"""
import logging
import os
import sys
import tempfile
from pathlib import Path

logging.disable(logging.CRITICAL)
db = Path(tempfile.mkdtemp()) / "dc1.db"
os.environ["AMLKIT_DB"] = str(db)
os.environ.pop("GCS_BUCKET", None)

from fastapi.testclient import TestClient  # noqa: E402

from amlkit import auth  # noqa: E402
from amlkit.api.app import app, limiter  # noqa: E402
from amlkit.cases.manager import close_relationship, onboard  # noqa: E402
from amlkit.cases.operators import grant_trial, provision_operator  # noqa: E402
from amlkit.db import connect  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tests"))
from conftest import seed_fresh_dataset  # noqa: E402  (repo's own test helper)

conn = connect(str(db))
seed_fresh_dataset(conn)
org = grant_trial(conn, org_name="Org DC1", operator_name="Mona MLRO",
                  email="mona@dc1.test", password="Str0ng!Passw0rd-m", days=30)
slug = conn.execute("SELECT slug FROM organizations WHERE id=?", (org["org_id"],)).fetchone()[0]
off = provision_operator(conn, "Omar Officer", "omar@dc1.test", "Str0ng!Passw0rd-o",
                         "officer", org_slug=slug)
omar_id = off.get("operator_id") or off.get("id")
conn.commit()
res = onboard(conn, org_id=org["org_id"], reference="DC1-1", full_name="Zed Synthetic Testperson",
              actor="Mona MLRO")
cust_id = getattr(res, "customer_id", res)
conn.commit()

limiter.reset()
tok = auth.create_session(conn, omar_id, org["org_id"])
conn.commit()
c = TestClient(app, raise_server_exceptions=False)
h = {"Authorization": f"Bearer {tok}"}
pdf = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"
base = f"/api/v1/customers/{cust_id}/documents"


def audit_count():
    return conn.execute("SELECT COUNT(*) FROM audit_log WHERE org_id=?", (org["org_id"],)).fetchone()[0]


up = c.post(base, params={"doc_type": "passport"}, files={"file": ("passport.pdf", pdf, "application/pdf")}, headers=h)
print("upload:", up.status_code, up.json() if up.status_code == 200 else up.text)
doc_id = up.json()["document_id"]
before = audit_count()
dl = c.get(f"{base}/{doc_id}", headers=h)
after = audit_count()
print("download:", dl.status_code, "bytes_match:", dl.content == pdf, "audit rows before/after:", before, after)
dl_actions = [r[0] for r in conn.execute(
    "SELECT action FROM audit_log WHERE org_id=? AND action LIKE 'document.%'", (org["org_id"],))]
print("document.* audit actions:", dl_actions)
dc1 = dl.status_code == 200 and after == before

close_relationship(conn, cust_id, org["org_id"], reason="str_filed", note="test exit", actor="Mona MLRO")
conn.commit()
status = conn.execute("SELECT status FROM customers WHERE id=?", (cust_id,)).fetchone()[0]
up2 = c.post(base, params={"doc_type": "late_add"}, files={"file": ("late.pdf", pdf, "application/pdf")}, headers=h)
print("customer status:", status, "| upload after close:", up2.status_code)
dc4 = status == "closed" and up2.status_code == 200
print(f"DC1_reproduced={dc1} DC4_reproduced={dc4}")
sys.exit(0 if dc1 else 1)

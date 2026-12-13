"""Lead repro (2026-12-13): AI1 + AI2 on POST /api/ai/draft-narrative.

AI1: with include_notes=true, case-note bodies (names, phone, ID numbers,
     tipping-off cautions) reach the model prompt verbatim; pii.redact() is
     not applied.
AI2: a successful call writes no audit row (who/when/which customer/notes).

Runtime, scratch SQLite DB, synthetic data, NO network: gemini._call is
replaced by a stub that records the prompt and returns fixed text, so nothing
leaves the machine. Session/CSRF checks are stubbed for one synthetic MLRO in
org 1 (auth on this route is already covered by tests/test_ai_narrative_csrf.py).

Exits 0 when the defect reproduces (notes verbatim AND no new audit row),
1 when fixed.

Run: PYTHONPATH=. python repro_lead/ai1_ai2_narrative_notes_no_audit_2026_12_13.py
"""
import os
import sqlite3
import sys
import tempfile

db_file = os.path.join(tempfile.mkdtemp(), "ai.db")
os.environ["AMLKIT_DB"] = db_file
os.environ.pop("GEMINI_API_KEY", None)

from amlkit.db import connect, utcnow  # noqa: E402

c = connect(db_file)
now = utcnow()
c.execute("INSERT INTO organizations (name,slug,status,created_at) VALUES ('t','t','active',?)", (now,))
c.execute("INSERT INTO operators (org_id,email,password_hash,name,role,is_active,created_at) "
          "VALUES (1,'m@t','x','Mona','mlro',1,?)", (now,))
c.execute("INSERT INTO customers (org_id, reference, customer_type, full_name, canonical_key, status,"
          " onboarded_at, created_at, updated_at) VALUES (1,'CUST-AI','natural','Synthetic Person',"
          "'synthetic person','active',?,?,?)", (now, now, now))
cust = c.execute("SELECT id FROM customers").fetchone()[0]
NOTE = ("Spoke to client Rashid Synthetic on +971501234567, EID 784-1990-1234567-1. "
        "Do NOT tell him about the STR.")
c.execute("INSERT INTO case_notes (org_id,customer_id,author,body,created_at) VALUES (1,?,?,?,?)",
          (cust, "Mona", NOTE, now))
c.commit()

from amlkit import pii  # noqa: E402
from amlkit.ai import gemini  # noqa: E402
from amlkit.api.routers import reports  # noqa: E402
from amlkit.auth import SessionInfo  # noqa: E402

captured = []
gemini._call = lambda prompt, json_response=False: (captured.append(prompt), "STUB NARRATIVE")[1]
reports.require_session = lambda request, db: SessionInfo(
    operator_id=1, org_id=1, operator_name="Mona", operator_role="mlro", email="m@t")
reports.require_csrf = lambda request, token: None

from fastapi.testclient import TestClient  # noqa: E402
from amlkit.api.app import app  # noqa: E402

app.state.limiter.enabled = False


def audit_count():
    k = sqlite3.connect(db_file)
    n = k.execute("SELECT COUNT(*) FROM audit_log").fetchone()[0]
    k.close()
    return n


with TestClient(app) as client:
    before = audit_count()
    r = client.post("/api/ai/draft-narrative",
                    data={"customer_id": str(cust), "include_notes": "true", "csrf_token": "x"})
    after = audit_count()

print("status:", r.status_code, r.json().get("narrative"))
prompt = captured[0] if captured else ""
verbatim = NOTE in prompt
redacted_form_present = pii.redact(NOTE) != NOTE and pii.redact(NOTE) in prompt
print("prompt sent to model:", bool(captured))
print("note body verbatim in prompt:", verbatim)
print("pii.redact() changes the note:", pii.redact(NOTE) != NOTE, "| redacted form used:", redacted_form_present)
print("audit rows before/after:", before, after)
ai1 = r.status_code == 200 and verbatim
ai2 = r.status_code == 200 and after == before
print(f"AI1_notes_verbatim={ai1} AI2_no_audit_row={ai2}")
print(f"AI1_AI2_reproduced={ai1 and ai2}")
sys.exit(0 if (ai1 and ai2) else 1)

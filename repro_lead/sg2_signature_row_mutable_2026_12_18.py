"""Lead repro (2026-12-18): SG1/SG2 -- typed signatures and case notes.

SG1: record_signature accepts any signer_name with role 'customer' (no check
     against the customer's name); signed_by records the operator.
SG2: `signatures` and `case_notes` have no append-only trigger, so a direct
     UPDATE succeeds and the stored content_hash goes stale. The skeptic's
     mitigation is also checked: the `signature.record` audit row (trigger
     protected) still carries the original content_hash, so the tamper is
     detectable by comparison -- but nothing in the app performs it.

Scratch SQLite DB, synthetic data, no network, no /system/* calls.
Exits 0 when SG2 reproduces (row mutable, no trigger), 1 when fixed.

Run: PATH=/usr/local/bin:/usr/bin:/bin PYTHONPATH=. python repro_lead/sg2_signature_row_mutable_2026_12_18.py
"""
import hashlib
import json
import logging
import os
import sqlite3
import sys
import tempfile
from pathlib import Path

logging.disable(logging.CRITICAL)
db = Path(tempfile.mkdtemp()) / "sg2.db"
os.environ["AMLKIT_DB"] = str(db)

from amlkit.cases.manager import add_case_note, onboard, record_signature  # noqa: E402
from amlkit.cases.operators import grant_trial  # noqa: E402
from amlkit.db import connect  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tests"))
from conftest import seed_fresh_dataset  # noqa: E402  (repo's own test helper)

conn = connect(str(db))
seed_fresh_dataset(conn)
org = grant_trial(conn, org_name="Org SG2", operator_name="Mona MLRO",
                  email="mona@sg2.test", password="Str0ng!Passw0rd-m", days=30)
org_id = org["org_id"]
res = onboard(conn, org_id=org_id, reference="SG2-1", full_name="Khalid Rahman",
              nationality="AE", actor="mona@sg2.test")
cid = res.customer_id

sid = record_signature(conn, cid, org_id, purpose="CDD acknowledgment",
                       statement="I confirm my details are accurate.",
                       signer_name="Somebody Else", signer_role="customer",
                       actor="mona@sg2.test")
row = conn.execute("SELECT signer_name, signer_role, signed_by, content_hash FROM signatures WHERE id=?",
                   (sid,)).fetchone()
print("SG1 signer_name:", row[0], "| role:", row[1], "| signed_by:", row[2],
      "| customer full_name: Khalid Rahman")
sg1 = row[0] != "Khalid Rahman" and row[1] == "customer"

nid = add_case_note(conn, cid, org_id, author="mona@sg2.test", body="Original note")

triggers = [r[0] for r in conn.execute(
    "SELECT name FROM sqlite_master WHERE type='trigger' AND tbl_name IN ('signatures','case_notes')")]
print("triggers on signatures/case_notes:", triggers)

mutable = True
try:
    with conn:
        conn.execute("UPDATE signatures SET statement='I waive all checks.' WHERE id=?", (sid,))
        conn.execute("UPDATE case_notes SET body='Edited note' WHERE id=?", (nid,))
except sqlite3.DatabaseError as e:
    mutable = False
    print("UPDATE refused:", e)

s = conn.execute("SELECT purpose, statement, signer_name, content_hash FROM signatures WHERE id=?",
                 (sid,)).fetchone()
recomputed = hashlib.sha256("\x1f".join([s[0], s[1], s[2]]).encode()).hexdigest()
audit_hash = None
for (d,) in conn.execute("SELECT detail FROM audit_log WHERE action='signature.record'"):
    audit_hash = json.loads(d).get("content_hash")
note = conn.execute("SELECT body FROM case_notes WHERE id=?", (nid,)).fetchone()[0]
print("after UPDATE: statement=%r note=%r" % (s[1], note))
print("stored hash == recompute:", s[3] == recomputed, "| audit hash == stored hash:", audit_hash == s[3])

sg2 = mutable and not triggers and s[3] != recomputed
print(f"SG1_reproduced={sg1} SG2_reproduced={sg2} audit_mitigation_holds={audit_hash == s[3]}")
sys.exit(0 if sg2 else 1)

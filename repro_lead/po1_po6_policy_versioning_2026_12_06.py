"""PO1 + PO6 repro (lead, 2026-12-06). Exit 0 = at least one defect reproduces.

PO1: policy versions are keyed on (org_id, title) only. Uploading the same title
     under a different category becomes the next version and the list marks every
     earlier version (any category) "not current". With ?category=AML_Policy the
     same list instead marks the old v2 current, so the two views disagree.
PO6: upload_policy runs SELECT MAX(version) before its INSERT inside a deferred
     transaction, and there is no UNIQUE(org_id, title, version). A second upload
     that lands between the SELECT and the INSERT gets the same version number.

Local temp SQLite only; storage.upload_policy is stubbed (no files written).
Run from the repo root: python repro_lead/po1_po6_policy_versioning_2026_12_06.py
"""
from __future__ import annotations

import os
import sqlite3
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from amlkit import db, storage  # noqa: E402
from amlkit.cases import manager  # noqa: E402

storage.upload_policy = lambda content, org_id, filename: f"stub/{org_id}/{filename}"

tmp = tempfile.mkdtemp()
path = os.path.join(tmp, "po.db")
conn = db.connect(path)
conn.execute(
    "INSERT INTO organizations (id, name, slug, created_at) VALUES (1, 'Org', 'org', '2026-01-01')"
)
conn.commit()

PDF = b"%PDF-1.4 stub"

# ---- PO1
manager.upload_policy(conn, 1, title="AML Policy", category="AML_Policy",
                      filename="a1.pdf", file_content=PDF, uploaded_by="mlro")
manager.upload_policy(conn, 1, title="AML Policy", category="AML_Policy",
                      filename="a2.pdf", file_content=PDF, uploaded_by="mlro")
_, v3 = manager.upload_policy(conn, 1, title="AML Policy", category="Other",
                              filename="slip.pdf", file_content=PDF, uploaded_by="mlro")
full = manager.list_policies(conn, 1)["AML Policy"]
current_all = [(p["version"], p["category"]) for p in full if p["is_current"]]
filtered = manager.list_policies(conn, 1, category="AML_Policy").get("AML Policy", [])
current_filtered = [(p["version"], p["category"]) for p in filtered if p["is_current"]]
aml_current_unfiltered = any(p["is_current"] and p["category"] == "AML_Policy" for p in full)
print(f"PO1 slip upload version={v3} current(all)={current_all} "
      f"current(category=AML_Policy)={current_filtered} "
      f"aml_policy_current_in_main_view={aml_current_unfiltered}")
po1 = (v3 == 3 and not aml_current_unfiltered)


# ---- PO6: interleave a second upload between the SELECT MAX and the INSERT.
class Interleaving(sqlite3.Connection):
    fired = False

    def execute(self, sql, *a):  # type: ignore[override]
        cur = super().execute(sql, *a)
        if "SELECT MAX(version)" in sql and not Interleaving.fired:
            Interleaving.fired = True
            other = db.connect(path)
            manager.upload_policy(other, 1, title="CDD", category="CDD_Procedures",
                                  filename="b.pdf", file_content=PDF, uploaded_by="mlro2")
            other.close()
        return cur


a = sqlite3.connect(path, timeout=5, factory=Interleaving)
a.row_factory = sqlite3.Row
a.execute("PRAGMA busy_timeout=5000")
err = None
try:
    manager.upload_policy(a, 1, title="CDD", category="CDD_Procedures",
                          filename="a.pdf", file_content=PDF, uploaded_by="mlro1")
except Exception as e:  # a lock error here would mean the race is closed
    err = repr(e)
rows = conn.execute(
    "SELECT version, uploaded_by FROM policy_documents WHERE org_id=1 AND title='CDD' ORDER BY id"
).fetchall()
versions = [(r["version"], r["uploaded_by"]) for r in rows]
print(f"PO6 interleaved uploads -> {versions} error={err}")
po6 = len(rows) == 2 and rows[0]["version"] == rows[1]["version"]

print(f"PO1_reproduced={po1} PO6_reproduced={po6}")
sys.exit(0 if (po1 or po6) else 1)

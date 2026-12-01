"""RX1: record_transaction accepts a far-future occurred_at and retention_until only ever extends.
Exit 0 = defect reproduces (retention pushed out to year+10 of a 2099 date); exit 1 = fixed (rejected)."""
import sys, os, tempfile
from amlkit import db
from amlkit.cases.manager import record_transaction
conn = db.connect(os.path.join(tempfile.mkdtemp(), "t.db"))
with conn:
    oid = conn.execute("INSERT INTO organizations (name, slug, created_at) VALUES ('O','o','2026-12-01')").lastrowid
    cid = conn.execute(
        "INSERT INTO customers (org_id, reference, full_name, canonical_key, customer_type, status, retention_until, onboarded_at, created_at, updated_at)"
        " VALUES (?, 'C-1','Test Person','test person','individual','active','2036-12-01','2026-12-01','2026-12-01','2026-12-01')", (oid,)).lastrowid
try:
    record_transaction(conn, cid, oid, direction="in", method="cash", amount=100, occurred_at="2099-01-01T00:00:00+00:00")
except Exception as e:
    print("rejected:", type(e).__name__, e); sys.exit(1)
r = conn.execute("SELECT retention_until FROM customers WHERE id=?", (cid,)).fetchone()[0]
print("retention_until after 2099-01-01 txn:", r)
sys.exit(0 if r and r[:4] == "2109" else 1)

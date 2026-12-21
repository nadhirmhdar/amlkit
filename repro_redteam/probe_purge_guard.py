"""Red-team 2026-12-21: purge_expired(dry_run=True) for a closed, past-retention customer with an OPEN screening alert, before and after loader.load() drops the entity (FG4 cascade). Scratch DB. Run with AMLKIT_SRC=<checkout of origin/master>. LOCAL ONLY."""
import os, sys, tempfile, logging
from pathlib import Path
ROOT = Path(os.environ.get("AMLKIT_SRC") or Path(__file__).resolve().parent.parent); sys.path.insert(0, str(ROOT)); logging.disable(logging.CRITICAL)
db = Path(tempfile.mkdtemp())/"s.db"; os.environ["AMLKIT_DB"] = str(db)
from amlkit.db import connect
from amlkit.cases.operators import grant_trial
from amlkit.cases.manager import purge_expired
from amlkit.ingest import loader
from amlkit.ingest.base import SourceEntity
from amlkit.match import cache
from amlkit.match.engine import screen
conn = connect(str(db)); PW = "Str0ng!Passw0rd"
org = grant_trial(conn, org_name="Org Alpha", operator_name="Ann", email="a@alpha.ae", password=PW, days=30); oid = org["org_id"]
def ins(table, **given):
    vals = dict(given)
    for _c, col, typ, nn, dflt, _pk in conn.execute(f"PRAGMA table_info({table})").fetchall():
        if nn and dflt is None and col not in vals and col != "id": vals[col] = 0 if "INT" in (typ or "").upper() else "2026-01-01T00:00:00+00:00"
    cur = conn.execute(f"INSERT INTO {table} ({','.join(vals)}) VALUES ({','.join('?'*len(vals))})", list(vals.values())); conn.commit(); return cur.lastrowid
cid = ins("customers", org_id=oid, reference="C-1", full_name="Test Designated Person", customer_type="natural", canonical_key="test designated person", status="closed", retention_until="2020-01-01T00:00:00+00:00")
class A:
    key = "un_consolidated"; title = "UN"; publisher = "UN"; source_url = "https://example.invalid"; licence = "test"; is_mandatory = True
    def fetch(self): return b"x"
    def parse(self, p): yield SourceEntity(source_id="E1", schema_type="Person", caption="Test Designated Person", names=[], countries=[], birth_date=None, gender=None, topics=["sanction"], programs=[], identifiers=[], listed_at=None, raw={})
class B(A):
    def parse(self, p): yield SourceEntity(source_id="E2", schema_type="Person", caption="Someone Else Entirely", names=[], countries=[], birth_date=None, gender=None, topics=["sanction"], programs=[], identifiers=[], listed_at=None, raw={})
loader.load(conn, A()); conn.commit(); cache.invalidate()
screen(conn, "Test Designated Person", org_id=oid, customer_id=cid, persist=True, notify=False)
print("open alerts for the customer:", conn.execute("select count(*) from alerts a join screenings s on s.id=a.screening_id where s.customer_id=? and a.status='open'", (cid,)).fetchone()[0])
def purge(label):
    r = purge_expired(conn, oid, dry_run=True); print(f" {label:44s} purged(dry)={r['purged']} skipped={[(s['customer_id'], s.get('reasons')) for s in r['skipped']]}")
purge("open alert present")
loader.load(conn, B()); conn.commit()
print("open alerts after the list drops the entity:", conn.execute("select count(*) from alerts where org_id=?", (oid,)).fetchone()[0])
purge("after the alert was cascade-deleted")

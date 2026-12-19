"""Red-team 2026-12-19: runtime cascade test for FG4. Build an alert with a four-eyes review row, a freeze obligation and a report attached, then load a list that no longer contains the entity. What survives? Scratch DB; rows inserted generically (every NOT NULL column without a default is filled). Run with AMLKIT_SRC=<checkout of origin/master>. LOCAL ONLY."""
import os, sys, tempfile, logging
from pathlib import Path
ROOT = Path(os.environ.get("AMLKIT_SRC") or Path(__file__).resolve().parent.parent); sys.path.insert(0, str(ROOT)); logging.disable(logging.CRITICAL)
db = Path(tempfile.mkdtemp())/"s.db"; os.environ["AMLKIT_DB"] = str(db)
from amlkit.db import connect
from amlkit.cases.operators import grant_trial
from amlkit.ingest import loader
from amlkit.ingest.base import SourceEntity
from amlkit.match import cache
from amlkit.match.engine import screen
conn = connect(str(db)); PW = "Str0ng!Passw0rd"
org = grant_trial(conn, org_name="Org Alpha", operator_name="Ann", email="a@alpha.ae", password=PW, days=30)
oid, opid = org["org_id"], org["operator_id"]
def ins(table, **given):
    vals = dict(given)
    for _c, col, typ, nn, dflt, _pk in conn.execute(f"PRAGMA table_info({table})").fetchall():
        if nn and dflt is None and col not in vals and col != "id":
            vals[col] = 0 if "INT" in (typ or "").upper() else ("{}" if "json" in col or col in ("detail", "payload") else "2026-01-01T00:00:00+00:00")
    cur = conn.execute(f"INSERT INTO {table} ({','.join(vals)}) VALUES ({','.join('?'*len(vals))})", list(vals.values())); conn.commit(); return cur.lastrowid
class A:
    key = "un_consolidated"; title = "UN"; publisher = "UN"; source_url = "https://example.invalid"; licence = "test"; is_mandatory = True
    def fetch(self): return b"x"
    def parse(self, p): yield SourceEntity(source_id="E1", schema_type="Person", caption="Test Designated Person", names=[], countries=[], birth_date=None, gender=None, topics=["sanction"], programs=[], identifiers=[], listed_at=None, raw={})
class B(A):
    def parse(self, p): yield SourceEntity(source_id="E2", schema_type="Person", caption="Someone Else Entirely", names=[], countries=[], birth_date=None, gender=None, topics=["sanction"], programs=[], identifiers=[], listed_at=None, raw={})
loader.load(conn, A()); conn.commit(); cache.invalidate()
r = screen(conn, "Test Designated Person", org_id=oid, persist=True, notify=False)
aid = conn.execute("select id from alerts where org_id=?", (oid,)).fetchone()[0]
conn.execute("update alerts set status='true_positive' where id=?", (aid,)); conn.commit()
tried = {}
for table, extra in (("alert_reviews", dict(org_id=oid, alert_id=aid)), ("freeze_obligations", dict(org_id=oid, alert_id=aid)), ("reports", dict(org_id=oid, alert_id=aid))):
    try: tried[table] = ins(table, **extra)
    except Exception as e: print(f" (could not seed {table}: {type(e).__name__}: {str(e)[:90]})")
def counts(): return {t: conn.execute(f"select count(*) from {t}").fetchone()[0] for t in ("alerts", "alert_reviews", "freeze_obligations", "reports", "audit_log")}
def alert_links():
    return {t: [tuple(x) for x in conn.execute(f"select id, alert_id from {t}")] for t in ("freeze_obligations", "reports") if t in tried}
print("before :", counts(), alert_links())
loader.load(conn, B()); conn.commit()
print("after  :", counts(), alert_links())

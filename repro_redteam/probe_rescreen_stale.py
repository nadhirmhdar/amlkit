"""Red-team 2026-12-17: rescreen_all() when NO sanctions data is loaded / the matching entity is gone. Does the summary or the customer state say anything? Scratch DB, one customer named like a listed test entity. Run with AMLKIT_SRC=<checkout of origin/master>. LOCAL ONLY."""
import os, sys, tempfile, logging
from pathlib import Path
ROOT = Path(os.environ.get("AMLKIT_SRC") or Path(__file__).resolve().parent.parent); sys.path.insert(0, str(ROOT)); logging.disable(logging.CRITICAL)
db = Path(tempfile.mkdtemp())/"s.db"; os.environ["AMLKIT_DB"] = str(db)
from amlkit.db import connect
from amlkit.cases.operators import grant_trial
from amlkit.ingest import loader
from amlkit.ingest.base import SourceEntity
from amlkit.match import cache
from amlkit.match.engine import rescreen_all
conn = connect(str(db)); PW = "Str0ng!Passw0rd"
org = grant_trial(conn, org_name="Org Alpha", operator_name="Ann", email="a@alpha.ae", password=PW, days=30)
def cust(ref, name):
    vals = {"org_id": org["org_id"], "reference": ref, "full_name": name, "customer_type": "natural", "canonical_key": name.lower()}
    for _c, col, typ, nn, dflt, _pk in conn.execute("PRAGMA table_info(customers)").fetchall():
        if nn and dflt is None and col not in vals and col != "id": vals[col] = 0 if "INT" in (typ or "").upper() else "2026-01-01T00:00:00+00:00"
    cur = conn.execute(f"INSERT INTO customers ({','.join(vals)}) VALUES ({','.join('?'*len(vals))})", list(vals.values())); conn.commit(); return cur.lastrowid
cid = cust("C-1", "Test Designated Person")
class A:
    key = "un_consolidated"; title = "UN"; publisher = "UN"; source_url = "https://example.invalid"; licence = "test"; is_mandatory = True
    def fetch(self): return b"x"
    def parse(self, p): yield SourceEntity(source_id="E1", schema_type="Person", caption="Test Designated Person", names=[], countries=[], birth_date=None, gender=None, topics=["sanction"], programs=[], identifiers=[], listed_at=None, raw={})
def run(label):
    cache.invalidate(); r = rescreen_all(conn, org["org_id"])
    alerts = conn.execute("select count(*) from alerts where org_id=?", (org["org_id"],)).fetchone()[0]
    print(f" {label:40s} summary={r} open alerts={alerts}")
run("NO datasets loaded")
loader.load(conn, A()); conn.commit(); run("list loaded (name matches the customer)")
conn.execute("delete from entities"); conn.commit(); run("entities removed (shrunken/emptied list)")
print("last screening row for the customer:", [tuple(x) for x in conn.execute("select id, hits, candidates, datasets_used from screenings where customer_id=? order by id desc limit 1", (cid,))])
print("== does a DECIDED alert survive the entity leaving the list? (loader.load() with a different list)")
class B(A):
    def parse(self, p): yield SourceEntity(source_id="E2", schema_type="Person", caption="Someone Else Entirely", names=[], countries=[], birth_date=None, gender=None, topics=["sanction"], programs=[], identifiers=[], listed_at=None, raw={})
loader.load(conn, A()); conn.commit(); run("re-load the original entity")
conn.execute("update alerts set status='true_positive' where org_id=?", (org["org_id"],)); conn.commit()
print(" alerts by status before:", [tuple(x) for x in conn.execute("select status, count(*) from alerts group by status")], "| freeze_obligations:", conn.execute("select count(*) from freeze_obligations").fetchone()[0])
loader.load(conn, B()); conn.commit()
print(" alerts by status after loader.load() of a list without that entity:", [tuple(x) for x in conn.execute("select status, count(*) from alerts group by status")], "| freeze_obligations:", conn.execute("select count(*) from freeze_obligations").fetchone()[0])

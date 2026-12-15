"""Red-team 2026-12-15: what does ad-hoc screening say when NO sanctions data is loaded, or all of it is stale? Mobile POST /api/v1/screen and web POST /screen. Scratch DB, one list with a known entity ("Test Designated Person"). Run with AMLKIT_SRC=<checkout of origin/master>. LOCAL ONLY."""
import os, sys, tempfile, logging, re
from pathlib import Path
from datetime import datetime, timedelta, timezone
ROOT = Path(os.environ.get("AMLKIT_SRC") or Path(__file__).resolve().parent.parent); sys.path.insert(0, str(ROOT)); logging.disable(logging.CRITICAL)
db = Path(tempfile.mkdtemp())/"s.db"; os.environ["AMLKIT_DB"] = str(db)
from fastapi.testclient import TestClient
from amlkit import auth
from amlkit.db import connect
from amlkit.cases.operators import grant_trial
from amlkit.ingest import loader
from amlkit.ingest.base import SourceEntity
from amlkit.match import cache
from amlkit.api.app import app, limiter
conn = connect(str(db)); PW = "Str0ng!Passw0rd"
org = grant_trial(conn, org_name="Org Alpha", operator_name="Ann", email="a@alpha.ae", password=PW, days=30)
tok = auth.create_session(conn, org["operator_id"], org["org_id"])
class A:
    key = "un_consolidated"; title = "UN"; publisher = "UN"; source_url = "https://example.invalid"; licence = "test"; is_mandatory = True
    def fetch(self): return b"x"
    def parse(self, p): yield SourceEntity(source_id="E1", schema_type="Person", caption="Test Designated Person", names=[], countries=[], birth_date=None, gender=None, topics=["sanction"], programs=[], identifiers=[], listed_at=None, raw={})
def mobile(label):
    limiter.reset(); cache.invalidate(); c = TestClient(app, raise_server_exceptions=False)
    r = c.post("/api/v1/screen", json={"name": "Test Designated Person"}, headers={"Authorization": f"Bearer {tok}"})
    j = r.json() if r.status_code == 200 else {}
    print(f" {label:44s} HTTP {r.status_code} clear={j.get('clear')} hits={len(j.get('hits', []))} candidates={j.get('candidates')} keys={sorted(j)[:8]}")
mobile("NO datasets loaded at all")
loader.load(conn, A()); conn.commit()
mobile("list loaded and fresh")
old = (datetime.now(timezone.utc) - timedelta(hours=2000)).isoformat()
conn.execute("update datasets set last_refresh=? where key='un_consolidated'", (old,)); conn.commit()
mobile("list loaded but 2000 h stale")
conn.execute("delete from entities"); conn.commit()
mobile("list stale AND emptied of entities")

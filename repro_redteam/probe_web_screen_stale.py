"""Red-team 2026-12-16: web POST /screen page text when no list is loaded / list stale+empty vs fresh. Does the HTML tell the operator the result is NOT a clean screen? Scratch DB. Run with AMLKIT_SRC=<checkout of origin/master>. LOCAL ONLY."""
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
def web(label):
    limiter.reset(); cache.invalidate(); c = TestClient(app, follow_redirects=False, raise_server_exceptions=False); c.cookies.set(auth.SESSION_COOKIE, tok)
    c.get("/screen"); r = c.post("/screen", data={"name": "Test Designated Person", "csrf_token": c.cookies.get(auth.CSRF_COOKIE) or ""})
    txt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", r.text))
    flags = {w: (w.lower() in txt.lower()) for w in ("no match", "clear", "stale", "not loaded", "no sanctions", "refresh", "incomplete", "coverage", "out of date")}
    print(f" {label:34s} HTTP {r.status_code}  words present: " + ", ".join(k for k, v in flags.items() if v))
web("NO datasets loaded")
loader.load(conn, A()); conn.commit(); web("list fresh")
conn.execute("update datasets set last_refresh=? where key='un_consolidated'", ((datetime.now(timezone.utc) - timedelta(hours=2000)).isoformat(),)); conn.commit(); web("list 2000 h stale")
conn.execute("delete from entities"); conn.commit(); web("list stale AND emptied")

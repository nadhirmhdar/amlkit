"""Red-team 2026-12-11: runtime check of indexing controls on token pages. For each anonymous page: X-Robots-Tag header, <meta name=robots>, canonical, robots.txt coverage. Run with AMLKIT_SRC=<checkout of origin/master>. LOCAL ONLY."""
import os, sys, tempfile, logging, re, sqlite3
from pathlib import Path
ROOT = Path(os.environ.get("AMLKIT_SRC") or Path(__file__).resolve().parent.parent); sys.path.insert(0, str(ROOT)); logging.disable(logging.CRITICAL)
db = Path(tempfile.mkdtemp())/"s.db"; os.environ["AMLKIT_DB"] = str(db)
from fastapi.testclient import TestClient
from amlkit import auth
from amlkit.db import connect
from amlkit.cases.operators import grant_trial
from amlkit.api.app import app, limiter
conn = connect(str(db)); PW = "Str0ng!Passw0rd"
org = grant_trial(conn, org_name="Org Alpha", operator_name="Mlro", email="mlro@alpha.ae", password=PW, days=30)
tok_unlock = None
try:
    row = conn.execute("select id from operators limit 1").fetchone()
    conn.execute("insert into unlock_tokens (operator_id, token_hash, created_at, expires_at) values (?,?,?,?)", (row["id"], auth._hash_token("T"*43) if hasattr(auth, "_hash_token") else "x", "2026-12-11T00:00:00+00:00", "2099-01-01T00:00:00+00:00")); conn.commit(); tok_unlock = "T"*43
except Exception as e: print(" (could not seed a live unlock token:", type(e).__name__, str(e)[:70], ")")
c = TestClient(app, follow_redirects=False, raise_server_exceptions=False)
def look(path):
    limiter.reset(); r = c.get(path); h = r.text
    meta = re.findall(r'<meta name="robots"[^>]*>', h); canon = re.findall(r'<link rel="canonical"[^>]*>', h)
    print(f" {r.status_code} {path[:34]:34s} X-Robots-Tag={r.headers.get('x-robots-tag')!r} meta-robots={meta or None} canonical={[x[:80] for x in canon] or None}")
print("== anonymous token / account pages")
for p in ("/unlock/" + "A"*43, *(["/unlock/" + tok_unlock] if tok_unlock else []), "/verify-email?token=" + "A"*43, "/setup?token=" + "A"*43, "/login", "/register-organization", "/mfa/verify"):
    look(p)
print("== robots.txt")
print(c.get("/robots.txt").text)

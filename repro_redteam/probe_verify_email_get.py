"""Red-team 2026-12-10: VE1 runtime check. A plain GET of the emailed /verify-email link (what a mail scanner does): does it consume the token and hand out a session? Then the real user's click. Analyst and MLRO. Run with AMLKIT_SRC=<checkout of origin/master>. LOCAL ONLY."""
import os, sys, tempfile, logging, sqlite3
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
def add_op(email, role):
    cols = {"org_id": org["org_id"], "name": email.split("@")[0], "email": email, "password_hash": auth.hash_password(PW), "role": role, "is_active": 1, "email_verified_at": None, "created_at": "2026-01-01T00:00:00+00:00"}
    cur = conn.execute(f"INSERT INTO operators ({','.join(cols)}) VALUES ({','.join('?'*len(cols))})", list(cols.values())); conn.commit(); return cur.lastrowid
def q(sql, *a):
    c = sqlite3.connect(db); r = c.execute(sql, a).fetchall(); c.close(); return r
for role in ("analyst", "mlro"):
    oid = add_op(f"{role}2@alpha.ae", role); tok = auth.create_email_verify_token(conn, oid); conn.commit()
    print(f"== {role}: operator {oid}")
    limiter.reset(); scanner = TestClient(app, follow_redirects=False, raise_server_exceptions=False)
    s0 = q("select count(*) from sessions")[0][0]
    r = scanner.get("/verify-email", params={"token": tok})
    print(f" scanner GET -> {r.status_code} location={r.headers.get('location','')!r} set-cookie session: {'amlkit_session' in r.headers.get('set-cookie','')}")
    print("   sessions minted:", q("select count(*) from sessions")[0][0] - s0, "| email_verified_at set:", bool(q("select email_verified_at from operators where id=?", oid)[0][0]), "| mfa_verified on session:", q("select mfa_verified from sessions order by id desc limit 1"))
    r2 = scanner.get("/customers"); print(f"   scanner then GET /customers -> {r2.status_code} {r2.headers.get('location','')!r}")
    limiter.reset(); user = TestClient(app, follow_redirects=False, raise_server_exceptions=False)
    r3 = user.get("/verify-email", params={"token": tok})
    print(f" real user clicks the same link -> {r3.status_code} body says invalid/used: {'invalid, expired, or already used' in r3.text}")

"""Red-team 2026-11-30: customer-CDD UAE PASS flow -- tenant isolation + cross-customer state replay. Two orgs (via grant_trial), one customer each, sessions minted directly (no network, no MFA UI). exchange_code/fetch_userinfo stubbed. Run with AMLKIT_SRC=<checkout of origin/master>. LOCAL ONLY."""
import os, sys, tempfile, logging, sqlite3
from pathlib import Path
ROOT = Path(os.environ.get("AMLKIT_SRC") or Path(__file__).resolve().parent.parent); sys.path.insert(0, str(ROOT)); logging.disable(logging.CRITICAL)
db = Path(tempfile.mkdtemp())/"s.db"
os.environ.update({"AMLKIT_DB": str(db), "UAEPASS_CLIENT_ID": "sandbox_stage", "UAEPASS_CLIENT_SECRET": "sandbox_stage"})
from fastapi.testclient import TestClient
from amlkit import auth, uaepass
from amlkit.db import connect
from amlkit.cases.operators import grant_trial
from amlkit.api.app import app, limiter
conn = connect(str(db)); PW = "Str0ng!Passw0rd"
A = grant_trial(conn, org_name="Org Alpha", operator_name="Ann", email="a@alpha.ae", password=PW, days=30)
B = grant_trial(conn, org_name="Org Bravo", operator_name="Bob", email="b@bravo.ae", password=PW, days=30)
def cust(org, ref, name):
    # manager.onboard refuses without fresh sanctions datasets in a scratch DB, so insert directly, filling every NOT NULL column that has no default
    vals = {"org_id": org, "reference": ref, "full_name": name, "customer_type": "natural", "canonical_key": name.lower()}
    for _cid, col, typ, notnull, dflt, _pk in conn.execute("PRAGMA table_info(customers)").fetchall():
        if notnull and dflt is None and col not in vals and col != "id":
            vals[col] = 0 if "INT" in (typ or "").upper() else "2026-01-01T00:00:00+00:00"
    cols = ",".join(vals); cur = conn.execute(f"INSERT INTO customers ({cols}) VALUES ({','.join('?'*len(vals))})", list(vals.values())); conn.commit(); return cur.lastrowid
ca, cb = cust(A["org_id"], "A-1", "Alpha Customer"), cust(B["org_id"], "B-1", "Bravo Customer")
print("customers: alpha", ca, "bravo", cb)
tok_a = auth.create_session(conn, A["operator_id"], A["org_id"]); tok_b = auth.create_session(conn, B["operator_id"], B["org_id"])
calls = []
def fake_exchange(config, code, redirect_uri): calls.append(code); return {"access_token": "t"}
def fake_userinfo(config, token): return uaepass._parse_userinfo({"sub": "uuid-1", "uuid": "uuid-1", "idn": "784000000000000", "fullnameEN": "Mallory Victim", "nationality": "ARE", "email": "m@x.ae", "mobile": "+971500000000", "userType": "SOP3", "gender": "Male"})
uaepass.exchange_code = fake_exchange; uaepass.fetch_userinfo = fake_userinfo
def client(tok=None):
    limiter.reset(); c = TestClient(app, follow_redirects=False, raise_server_exceptions=False)
    if tok: c.cookies.set(auth.SESSION_COOKIE, tok)
    return c
def q(sql, *a):
    c = sqlite3.connect(db); r = c.execute(sql, a).fetchall(); c.close(); return r
def show(label, r): print(f" {r.status_code} {label:58s} -> {r.headers.get('location','')[:90]}")
print("== start")
show("anon start (alpha cust)", client().get(f"/customers/{ca}/uaepass/start"))
n = q("select count(*) from uaepass_states")[0][0]
show("ALPHA operator starts BRAVO's customer (cross-tenant)", client(tok_a).get(f"/customers/{cb}/uaepass/start")); print("   states created by cross-tenant start:", q("select count(*) from uaepass_states")[0][0] - n)
show("ALPHA operator starts nonexistent customer 99999", client(tok_a).get("/customers/99999/uaepass/start"))
c = client(tok_a); r = c.get(f"/customers/{ca}/uaepass/start"); show("ALPHA starts own customer", r); st = c.cookies.get(auth.UAEPASS_STATE_COOKIE)
print("== callback")
vb = lambda: q("select count(*) from uaepass_verifications where customer_id=?", cb)[0][0]
cbb = client(tok_b); cbb.cookies.set(auth.UAEPASS_STATE_COOKIE, st); b0 = vb()
show("BRAVO operator replays ALPHA's state on BRAVO's customer", cbb.get(f"/customers/{cb}/uaepass/callback", params={"code": "x", "state": st}))
print("   verifications written for bravo customer:", vb() - b0, "| exchange calls:", len(calls))
cab = client(tok_a); cab.cookies.set(auth.UAEPASS_STATE_COOKIE, st)
show("ALPHA operator uses own state on BRAVO's customer id", cab.get(f"/customers/{cb}/uaepass/callback", params={"code": "x", "state": st}))
print("   verifications written for bravo customer:", vb() - b0, "| exchange calls:", len(calls))
cok = client(tok_a); cok.cookies.set(auth.UAEPASS_STATE_COOKIE, st)
show("ALPHA operator, correct customer (control)", cok.get(f"/customers/{ca}/uaepass/callback", params={"code": "x", "state": st}))
print("   alpha verifications:", q("select count(*) from uaepass_verifications where customer_id=?", ca)[0][0], "| org_id on row:", q("select org_id from uaepass_verifications where customer_id=?", ca))
cr = client(tok_a); cr.cookies.set(auth.UAEPASS_STATE_COOKIE, st)
show("REPLAY of the consumed state", cr.get(f"/customers/{ca}/uaepass/callback", params={"code": "x", "state": st}))
print("   alpha verifications after replay:", q("select count(*) from uaepass_verifications where customer_id=?", ca)[0][0])
print("== operator-SSO state reused on the customer callback (purpose confusion)")
o = client(); o.get("/auth/uaepass/start"); s_op = o.cookies.get(auth.UAEPASS_STATE_COOKIE)
cc = client(tok_a); cc.cookies.set(auth.UAEPASS_STATE_COOKIE, s_op); a0 = q("select count(*) from uaepass_verifications")[0][0]
show("operator_sso state on customer callback", cc.get(f"/customers/{ca}/uaepass/callback", params={"code": "x", "state": s_op}))
print("   new verifications:", q("select count(*) from uaepass_verifications")[0][0] - a0)

"""Red-team 2026-12-02: operator-SSO account-linking policy end to end through /auth/uaepass/callback. Stubbed token exchange + userinfo (no network). Cases: assurance level, unverified/inactive operator, email case, already-linked uuid, empty uuid/email, MLRO MFA lock after SSO. Run with AMLKIT_SRC=<checkout of origin/master>. LOCAL ONLY."""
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
org = grant_trial(conn, org_name="Org Alpha", operator_name="Mlro One", email="mlro@alpha.ae", password=PW, days=30)
def add_op(email, role, verified=True, active=True, uuid=None):
    cols = {"org_id": org["org_id"], "name": email.split("@")[0], "email": email, "password_hash": auth.hash_password(PW), "role": role, "is_active": int(active),
            "email_verified_at": "2026-01-01T00:00:00+00:00" if verified else None, "created_at": "2026-01-01T00:00:00+00:00", "uaepass_uuid": uuid}
    cur = conn.execute(f"INSERT INTO operators ({','.join(cols)}) VALUES ({','.join('?'*len(cols))})", list(cols.values())); conn.commit(); return cur.lastrowid
add_op("analyst@alpha.ae", "analyst"); add_op("unverified@alpha.ae", "analyst", verified=False); add_op("inactive@alpha.ae", "analyst", active=False)
add_op("linked@alpha.ae", "analyst", uuid="uuid-linked"); add_op("MixedCase@Alpha.ae", "analyst")
prof = {}
uaepass.exchange_code = lambda *a, **k: {"access_token": "t"}
uaepass.fetch_userinfo = lambda *a, **k: uaepass._parse_userinfo(dict(prof))
def q(sql, *a):
    c = sqlite3.connect(db); r = c.execute(sql, a).fetchall(); c.close(); return r
def attempt(label, **p):
    prof.clear(); prof.update(p)
    limiter.reset(); c = TestClient(app, follow_redirects=False, raise_server_exceptions=False)
    c.get("/auth/uaepass/start"); st = c.cookies.get(auth.UAEPASS_STATE_COOKIE)
    s0 = q("select count(*) from sessions")[0][0]
    r = c.get("/auth/uaepass/callback", params={"code": "x", "state": st})
    minted = q("select count(*) from sessions")[0][0] - s0
    print(f" {r.status_code} {label:58s} -> {r.headers.get('location','')[:50]:22s} session_minted={minted}")
    return c, r
base = {"uuid": "u-new", "idn": "784000000000001", "fullnameEN": "Test Person", "nationality": "ARE"}
print("== assurance level on first email link")
attempt("SOP1 email=analyst (must NOT link)", **base, email="analyst@alpha.ae", userType="SOP1")
print("   uuid linked after SOP1:", q("select uaepass_uuid from operators where email='analyst@alpha.ae'"))
attempt("missing userType email=analyst (must NOT link)", **base, email="analyst@alpha.ae")
attempt("SOP2 email=analyst (links)", **base, email="analyst@alpha.ae", userType="SOP2")
print("   uuid linked after SOP2:", q("select uaepass_uuid from operators where email='analyst@alpha.ae'"))
print("== operator state")
attempt("SOP3 email=unverified@ (must NOT link)", **{**base, "uuid": "u-2"}, email="unverified@alpha.ae", userType="SOP3")
attempt("SOP3 email=inactive@ (must NOT link)", **{**base, "uuid": "u-3"}, email="inactive@alpha.ae", userType="SOP3")
attempt("SOP3 email case variant of MixedCase@Alpha.ae", **{**base, "uuid": "u-4"}, email="  MIXEDCASE@alpha.AE ", userType="SOP3")
print("== identity edge cases")
attempt("already-linked operator, DIFFERENT uuid, SOP3 (must NOT relink)", **{**base, "uuid": "u-other"}, email="linked@alpha.ae", userType="SOP3")
print("   linked@ uuid still:", q("select uaepass_uuid from operators where email='linked@alpha.ae'"))
attempt("stored uuid matches, SOP1 (uuid path ignores assurance)", **{**base, "uuid": "uuid-linked"}, email="whatever@evil.ae", userType="SOP1")
attempt("no uuid in profile, SOP3 email=analyst", **{k: v for k, v in base.items() if k != "uuid"}, email="analyst@alpha.ae", userType="SOP3")
attempt("no email, unknown uuid", **{**base, "uuid": "u-5"}, userType="SOP3")
print("== password-locked operator (8 wrong passwords) vs SSO")
conn.execute("update operators set locked_until=? where email='analyst@alpha.ae'", ("2099-01-01T00:00:00+00:00",)); conn.commit()
attempt("linked analyst, account locked_until in future (must refuse)", **{**base, "uuid": "u-new"}, email="analyst@alpha.ae", userType="SOP3")
conn.execute("update operators set locked_until=NULL where email='analyst@alpha.ae'"); conn.commit()
print("== MLRO + MFA")
c, r = attempt("SOP3 email=mlro@alpha.ae (links the MLRO)", **{**base, "uuid": "u-mlro"}, email="mlro@alpha.ae", userType="SOP3")
r2 = c.get("/customers"); print("   MLRO session then GET /customers ->", r2.status_code, r2.headers.get("location", "")[:40], "(expect redirect to /mfa/verify or /mfa/setup)")
print("   mfa_verified on newest session:", q("select mfa_verified from sessions order by id desc limit 1"))
print("== audit rows for SSO:", [tuple(x) for x in q("select action, count(*) from audit_log where action like '%uaepass%' or action like '%sso%' or action like 'operator.login%' group by action")])

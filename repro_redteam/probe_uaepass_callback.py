"""Red-team 2026-11-29: operator SSO callback /auth/uaepass/callback -- state binding (cookie + DB row), replay, expiry, odd inputs. exchange_code is stubbed so NO network call is made; sandbox_stage creds are dummies. Run with AMLKIT_SRC=<checkout of origin/master>. LOCAL ONLY."""
import os, sys, tempfile, logging, sqlite3
from pathlib import Path
ROOT = Path(os.environ.get("AMLKIT_SRC") or Path(__file__).resolve().parent.parent); sys.path.insert(0, str(ROOT)); logging.disable(logging.CRITICAL)
db = Path(tempfile.mkdtemp())/"s.db"
os.environ.update({"AMLKIT_DB": str(db), "UAEPASS_CLIENT_ID": "sandbox_stage", "UAEPASS_CLIENT_SECRET": "sandbox_stage"})
from fastapi.testclient import TestClient
from amlkit import auth, uaepass
from amlkit.api.app import app, limiter
calls = []
def fake_exchange(config, code, redirect_uri): calls.append(code); raise uaepass.UaePassError("stubbed: no network")
uaepass.exchange_code = fake_exchange
def q(sql, *a):
    c = sqlite3.connect(db); r = c.execute(sql, a).fetchall(); c.close(); return r
def fresh():
    limiter.reset(); c = TestClient(app, follow_redirects=False, raise_server_exceptions=False); return c
def start(c):
    r = c.get("/auth/uaepass/start"); st = c.cookies.get(auth.UAEPASS_STATE_COOKIE)
    return r.status_code, st
def show(label, r, extra=""):
    loc = r.headers.get("location", "")[:110]
    print(f" {r.status_code} {label:46s} {loc} {extra}")
c = fresh(); sc, st = start(c); print("start ->", sc, "state cookie set:", bool(st), "| uaepass_states rows:", q("select count(*) from uaepass_states")[0][0])
print("== callback variants")
c1 = fresh(); r = c1.get("/auth/uaepass/callback", params={"code": "x", "state": st}); show("no cookie, valid state", r)
c2 = fresh(); c2.cookies.set(auth.UAEPASS_STATE_COOKIE, "other"); r = c2.get("/auth/uaepass/callback", params={"code": "x", "state": st}); show("cookie != state", r)
c3 = fresh(); c3.cookies.set(auth.UAEPASS_STATE_COOKIE, "forged"); r = c3.get("/auth/uaepass/callback", params={"code": "x", "state": "forged"}); show("cookie == state but unknown to DB", r)
c4 = fresh(); r = c4.get("/auth/uaepass/callback", params={"code": "x", "state": ""}); show("empty state", r)
c5 = fresh(); r = c5.get("/auth/uaepass/callback"); show("no params", r)
print("== valid state: first use, then replay")
ca = fresh(); _, s1 = start(ca); r = ca.get("/auth/uaepass/callback", params={"code": "abc", "state": s1}); show("valid cookie+state, stubbed exchange fails", r, f"exchange_calls={len(calls)}")
r = ca.get("/auth/uaepass/callback", params={"code": "abc", "state": s1}); show("REPLAY same state", r, f"exchange_calls={len(calls)}")
print("== expiry")
cb = fresh(); _, s2 = start(cb); q_ = sqlite3.connect(db); q_.execute("update uaepass_states set expires_at='2000-01-01T00:00:00+00:00' where consumed_at is null"); q_.commit(); q_.close()
r = cb.get("/auth/uaepass/callback", params={"code": "abc", "state": s2}); show("EXPIRED state", r, f"exchange_calls={len(calls)}")
print("== odd inputs")
for label, params in [("huge state (1MB)", {"code": "x", "state": "A"*1_000_000}), ("huge code (1MB)", {"code": "A"*1_000_000, "state": "s"}), ("CRLF in state", {"code": "x", "state": "a\r\nSet-Cookie: x=1"}),
                      ("error param from IdP", {"error": "access_denied", "state": "s"}), ("unicode state", {"code": "x", "state": "ß✓"})]:
    cc = fresh(); 
    try: r = cc.get("/auth/uaepass/callback", params=params); show(label, r, f"| Set-Cookie sessions: {'amlkit_session' in r.headers.get('set-cookie','')}")
    except Exception as e: print(f" EXC {label}: {type(e).__name__} {str(e)[:80]}")
print("== sessions minted by any probe:", q("select count(*) from sessions")[0][0] if q("select name from sqlite_master where name='sessions'") else "n/a")
print("== customer-flow callback without session:")
r = fresh().get("/customers/1/uaepass/callback", params={"code": "x", "state": "s"}); show("GET /customers/1/uaepass/callback (anon)", r)
print("== uaepass off when creds unset"); 
for k in ("UAEPASS_CLIENT_ID", "UAEPASS_CLIENT_SECRET"): os.environ.pop(k, None)
r = fresh().get("/auth/uaepass/start"); show("start with no creds", r)
r = fresh().get("/auth/uaepass/callback", params={"code": "x", "state": "s"}); show("callback with no creds", r)

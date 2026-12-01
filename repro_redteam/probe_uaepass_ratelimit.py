"""Red-team 2026-12-01: per-IP rate limit (documented 10/minute) on the four UAE PASS routes, plus whether an X-Forwarded-For header lets one client dodge it. exchange_code stubbed (no network). Run with AMLKIT_SRC=<checkout of origin/master>. LOCAL ONLY."""
import os, sys, tempfile, logging
from pathlib import Path
ROOT = Path(os.environ.get("AMLKIT_SRC") or Path(__file__).resolve().parent.parent); sys.path.insert(0, str(ROOT)); logging.disable(logging.CRITICAL)
os.environ.update({"AMLKIT_DB": str(Path(tempfile.mkdtemp())/"s.db"), "UAEPASS_CLIENT_ID": "sandbox_stage", "UAEPASS_CLIENT_SECRET": "sandbox_stage"})
from fastapi.testclient import TestClient
from amlkit import uaepass
from amlkit.api.app import app, limiter
uaepass.exchange_code = lambda *a, **k: (_ for _ in ()).throw(uaepass.UaePassError("stub"))
def run(path, n=14, headers=None, label=None):
    limiter.reset(); c = TestClient(app, follow_redirects=False, raise_server_exceptions=False)
    codes = [c.get(path, params={"code": "x", "state": f"s{i}"} if "callback" in path else None, headers=headers or {}).status_code for i in range(n)]
    print(f" {label or path:46s} {codes}  first 429 at request #{codes.index(429)+1 if 429 in codes else 'none'}")
for p in ("/auth/uaepass/start", "/auth/uaepass/callback", "/customers/1/uaepass/start", "/customers/1/uaepass/callback"): run(p)
print("== X-Forwarded-For rotation (does a spoofed header give each request a fresh bucket?)")
limiter.reset(); c = TestClient(app, follow_redirects=False, raise_server_exceptions=False)
codes = [c.get("/auth/uaepass/callback", params={"code": "x", "state": f"s{i}"}, headers={"X-Forwarded-For": f"10.0.0.{i}"}).status_code for i in range(14)]
print(f" {'callback, rotating X-Forwarded-For':46s} {codes}  first 429 at #{codes.index(429)+1 if 429 in codes else 'none'}  | AMLKIT_BEHIND_PROXY={os.environ.get('AMLKIT_BEHIND_PROXY')!r}")
os.environ["AMLKIT_BEHIND_PROXY"] = "1"
try:
    limiter.reset(); c = TestClient(app, follow_redirects=False, raise_server_exceptions=False)
    codes = [c.get("/auth/uaepass/callback", params={"code": "x", "state": f"s{i}"}, headers={"X-Forwarded-For": f"10.0.0.{i}"}).status_code for i in range(14)]
    print(f" {'same with AMLKIT_BEHIND_PROXY=1 set at runtime':46s} {codes}  first 429 at #{codes.index(429)+1 if 429 in codes else 'none'}  (env may only be read at import time)")
except Exception as e: print(" proxy-mode run failed:", type(e).__name__, str(e)[:80])

"""Red-team 2026-12-03: oversize query strings / cookies delivered straight to the ASGI app (bypassing httpx's 64 KB URL limit, which blocked this check on 2026-11-29/12-01). Targets: UAE PASS callbacks, /login GET, /unlock/{token}, /register-organization. Measures status, time, and whether the process stays healthy. Run with AMLKIT_SRC=<checkout of origin/master>. LOCAL ONLY."""
import os, sys, tempfile, logging, asyncio, time
from pathlib import Path
ROOT = Path(os.environ.get("AMLKIT_SRC") or Path(__file__).resolve().parent.parent); sys.path.insert(0, str(ROOT)); logging.disable(logging.CRITICAL)
os.environ.update({"AMLKIT_DB": str(Path(tempfile.mkdtemp())/"s.db"), "UAEPASS_CLIENT_ID": "sandbox_stage", "UAEPASS_CLIENT_SECRET": "sandbox_stage"})
from amlkit import uaepass
from amlkit.api.app import app, limiter
uaepass.exchange_code = lambda *a, **k: (_ for _ in ()).throw(uaepass.UaePassError("stub"))
async def call(path, query=b"", headers=None, method="GET"):
    status = []; sent = False
    scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": method, "scheme": "http", "path": path, "raw_path": path.encode(), "query_string": query,
             "headers": [(b"host", b"testserver")] + (headers or []), "client": ("203.0.113.9", 1234), "server": ("testserver", 80)}
    async def receive():
        nonlocal sent
        if not sent: sent = True; return {"type": "http.request", "body": b"", "more_body": False}
        return {"type": "http.disconnect"}
    async def send(msg):
        if msg["type"] == "http.response.start": status.append(msg["status"])
    t = time.time()
    try: await app(scope, receive, send); out = status[0] if status else "no response"
    except Exception as e: out = f"EXC {type(e).__name__}: {str(e)[:60]}"
    return out, time.time() - t
def run(label, *a, **k):
    limiter.reset(); out, dt = asyncio.run(call(*a, **k)); print(f" {str(out):>8} {dt*1000:7.0f} ms  {label}")
for n, tag in ((10**5, "100 KB"), (10**6, "1 MB"), (10**7, "10 MB")):
    big = b"A" * n
    run(f"UAE PASS callback, state={tag}", "/auth/uaepass/callback", b"code=x&state=" + big)
    run(f"UAE PASS callback, code={tag}", "/auth/uaepass/callback", b"code=" + big + b"&state=s")
    run(f"customer callback, state={tag} (anon)", "/customers/1/uaepass/callback", b"code=x&state=" + big)
    run(f"/login GET with next={tag}", "/login", b"next=" + big)
    run(f"GET / with Cookie of {tag}", "/", b"", headers=[(b"cookie", b"amlkit_session=" + big)])
    run(f"GET /unlock/<token {tag}>", "/unlock/" + "A" * n)
run("query with 50,000 repeated params", "/auth/uaepass/callback", b"&".join([b"state=a"] * 50000))
run("query with NUL / invalid UTF-8", "/auth/uaepass/callback", b"code=%00&state=%ff%fe")
run("path with 100,000 slashes", "/" + "/" * 100000)
print("== app still healthy:"); run("GET /login after all of the above", "/login")
print("== response size / reflection for 1 MB inputs")
async def size(path, query=b""):
    body = []; sent = False
    scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": "GET", "scheme": "http", "path": path, "raw_path": path.encode(), "query_string": query,
             "headers": [(b"host", b"testserver")], "client": ("203.0.113.9", 1234), "server": ("testserver", 80)}
    async def receive():
        nonlocal sent
        if not sent: sent = True; return {"type": "http.request", "body": b"", "more_body": False}
        return {"type": "http.disconnect"}
    async def send(msg):
        if msg["type"] == "http.response.body": body.append(msg.get("body", b""))
    await app(scope, receive, send); return b"".join(body)
for label, path, query in (("/login?next=1MB", "/login", b"next=" + b"A" * 10**6), ("/unlock/<1MB>", "/unlock/" + "A" * 10**6, b""), ("/auth/uaepass/callback?state=1MB", "/auth/uaepass/callback", b"code=x&state=" + b"A" * 10**6)):
    limiter.reset(); b = asyncio.run(size(path, query)); print(f" {label:36s} response bytes={len(b):>8}  reflects input={b'A'*1000 in b}")
print("== /unlock/{token} reflection escaping")
from urllib.parse import quote
tok = '<script>alert(1)</script>"\'&'
limiter.reset(); b = asyncio.run(size("/unlock/" + quote(tok, safe=""), b"")).decode("utf-8", "replace")
print(" raw '<script>alert' present:", "<script>alert" in b, "| escaped form present:", "&lt;script&gt;alert" in b)

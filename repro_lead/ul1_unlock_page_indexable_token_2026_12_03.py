"""UL1 (skeptic + red-team 2026-12-03): GET /unlock/{live token} renders a page
with no robots noindex meta, whose <link rel=canonical> and og:url carry the
live unlock token, and robots.txt does not disallow /unlock.

Exit 0 = defect reproduces (all three hold). Exit 1 = fixed.
Local only: scratch DB, TestClient, no network, no /system/* call.
"""
import os, sys, tempfile, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tests"))
tmp = Path(tempfile.mkdtemp())
os.environ["AMLKIT_DB"] = str(tmp / "t.db")
os.environ["AMLKIT_REGISTRATION_INVITE_CODE"] = "test-invite"

from fastapi.testclient import TestClient  # noqa: E402
from amlkit.api.app import app  # noqa: E402
from amlkit import db as dbm, auth  # noqa: E402
app.state.limiter.enabled = False

c = TestClient(app)
r = c.post("/api/v1/auth/register-organization", json={
    "org_name": "Lead UL1 Firm", "name": "lead", "email": "ul1@example.test",
    "password": "A-strong-password-1", "invite_code": "test-invite"})
assert r.status_code == 200, r.text
conn = dbm.connect(Path(os.environ["AMLKIT_DB"]))
op_id = conn.execute("SELECT id FROM operators WHERE email='ul1@example.test'").fetchone()[0]
tok = auth.create_unlock_token(conn, op_id); conn.commit()

page = c.get(f"/unlock/{tok}")
html = page.text
live = "unlock-confirm" in html
noindex = bool(re.search(r'<meta name="robots"[^>]*noindex', html))
canon_tok = bool(re.search(r'<link rel="canonical" href="[^"]*' + re.escape(tok), html))
og_tok = bool(re.search(r'property="og:url" content="[^"]*' + re.escape(tok), html))
robots = c.get("/robots.txt").text
robots_blocks = "Disallow: /unlock" in robots
print(f"status={page.status_code} confirm_page={live} noindex={noindex} "
      f"token_in_canonical={canon_tok} token_in_og_url={og_tok} robots_disallow_unlock={robots_blocks}")
defect = live and not noindex and (canon_tok or og_tok) and not robots_blocks
print("UL1 reproduces" if defect else "UL1 not reproduced")
sys.exit(0 if defect else 1)

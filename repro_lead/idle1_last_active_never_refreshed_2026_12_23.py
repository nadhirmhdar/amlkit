"""Lead 2026-12-23: IDLE1 (skeptic, found while checking mlro-user MB6):
`sessions.last_active` is never refreshed, so the "idle timeout" (p14) is in
practice an absolute 8-hour login lifetime, web and mobile.

auth.resolve_session rejects a session whose last_active is older than
IDLE_TIMEOUT_HOURS (8). auth.update_session_activity is the only writer that
moves last_active forward and nothing calls it (auth.py:380-401 on f3c8227).

Steps (scratch DB, synthetic org + officer, TestClient, no network):
  1. mint a session for an officer (no MFA by design), then backdate created_at
     and last_active to 7h55m ago, i.e. "signed in 7h55m ago, working since";
  2. make 5 authenticated mobile requests -> all 200;
  3. read last_active: if refreshed it would be ~now; the defect keeps it at 7h55m ago;
  4. let 10 minutes pass (shift last_active by -10 min, as the clock would)
     and call again -> 401, although the user was active 10 minutes earlier.

Exit 0 when the defect reproduces. LOCAL ONLY.
Run: PYTHONPATH=. python repro_lead/idle1_last_active_never_refreshed_2026_12_23.py
"""
import logging
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

logging.disable(logging.CRITICAL)
db_path = str(Path(tempfile.mkdtemp()) / "idle1.db")
os.environ["AMLKIT_DB"] = db_path
os.environ.pop("AMLKIT_IDLE_TIMEOUT_HOURS", None)

from fastapi.testclient import TestClient  # noqa: E402

from amlkit import auth  # noqa: E402
from amlkit.api.app import app  # noqa: E402
from amlkit.db import connect, utcnow  # noqa: E402

conn = connect(db_path)
with conn:
    org = conn.execute("INSERT INTO organizations (name, slug, created_at) VALUES ('Idle Repro Org','idle-repro',?)",
                       (utcnow(),)).lastrowid
    op = conn.execute(
        "INSERT INTO operators (org_id, name, email, password_hash, role, email_verified_at, created_at)"
        " VALUES (?, 'officer1', 'officer1@example.test', 'x', 'officer', ?, ?)",
        (org, utcnow(), utcnow())).lastrowid
token = auth.create_session(conn, op, org)
th = auth._token_hash(token)


def set_last_active(dt):
    s = dt.isoformat(timespec="seconds")
    conn.execute("UPDATE sessions SET last_active=?, created_at=? WHERE token_hash=?", (s, s, th))
    conn.commit()


def last_active():
    return conn.execute("SELECT last_active FROM sessions WHERE token_hash=?", (th,)).fetchone()[0]


now = datetime.now(timezone.utc)
signed_in = now - timedelta(hours=7, minutes=55)
set_last_active(signed_in)
before = last_active()

client = TestClient(app)
h = {"Authorization": f"Bearer {token}"}
codes = [client.get("/api/v1/auth/me", headers=h).status_code for _ in range(5)]
after = last_active()
refreshed = datetime.fromisoformat(after) > now - timedelta(minutes=5)
print(f"5 authenticated requests: {codes}")
print(f"last_active before={before} after={after} refreshed_by_requests={refreshed}")

# 10 minutes pass. If activity were tracked, last_active would be ~10 min ago now.
set_last_active(datetime.fromisoformat(after) - timedelta(minutes=10))
code_after = client.get("/api/v1/auth/me", headers=h).status_code
print(f"request 10 minutes after the last activity: {code_after}")

ok = all(c == 200 for c in codes) and not refreshed and code_after == 401
print(f"IDLE1_reproduced={ok}")
sys.exit(0 if ok else 1)

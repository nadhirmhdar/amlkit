"""Lead repro (2026-12-15): RA1/RA2 -- reactivating a deactivated operator
restores their old password with no forced reset, and the audit row has no detail.

Runtime, scratch SQLite DB, synthetic data, no network, no /system/* calls.
Drives the real web routes POST /admin/operators/{id}/deactivate and
/reactivate as an MLRO (cookie session + CSRF). Exits 0 when the defect
reproduces, 1 when it is fixed.

Run: PATH=/usr/local/bin:/usr/bin:/bin PYTHONPATH=. python repro_lead/ra1_reactivation_restores_old_password_2026_12_15.py
"""
import logging
import os
import sys
import tempfile
from pathlib import Path

logging.disable(logging.CRITICAL)
db = Path(tempfile.mkdtemp()) / "ra1.db"
os.environ["AMLKIT_DB"] = str(db)
os.environ.pop("AMLKIT_SINGLE_OPERATOR_MODE", None)

from fastapi.testclient import TestClient  # noqa: E402

from amlkit import auth  # noqa: E402
from amlkit.api.app import app, limiter  # noqa: E402
from amlkit.cases.operators import grant_trial, provision_operator  # noqa: E402
from amlkit.db import connect  # noqa: E402

PW = "Str0ng!Passw0rd-old"
conn = connect(str(db))
org = grant_trial(conn, org_name="Org RA1", operator_name="Mona MLRO",
                  email="mona@ra1.test", password="Str0ng!Passw0rd-m", days=30)
slug = conn.execute("SELECT slug FROM organizations WHERE id=?", (org["org_id"],)).fetchone()[0]
off = provision_operator(conn, "Omar Officer", "omar@ra1.test", PW, "officer", org_slug=slug)
omar_id = off.get("operator_id") or off.get("id")
conn.commit()

limiter.reset()
c = TestClient(app, raise_server_exceptions=False)
tok = auth.create_session(conn, org["operator_id"], org["org_id"])
omar_old_tok = auth.create_session(conn, omar_id, org["org_id"])
conn.commit()
csrf = auth.new_csrf_token()
c.cookies.set(auth.SESSION_COOKIE, tok)
c.cookies.set(auth.CSRF_COOKIE, csrf)

r1 = c.post(f"/admin/operators/{omar_id}/deactivate", data={"csrf_token": csrf}, follow_redirects=False)
hash_before = conn.execute("SELECT password_hash FROM operators WHERE id=?", (omar_id,)).fetchone()[0]
r2 = c.post(f"/admin/operators/{omar_id}/reactivate", data={"csrf_token": csrf}, follow_redirects=False)
row = conn.execute("SELECT is_active, password_hash FROM operators WHERE id=?", (omar_id,)).fetchone()
cols = [r[1] for r in conn.execute("PRAGMA table_info(operators)")]
force_cols = [x for x in cols if "must" in x or "force" in x or "reset" in x]
old_session_alive = auth.resolve_session(conn, omar_old_tok) is not None
try:
    auth.login(conn, "omar@ra1.test", PW)
    old_pw_login = True
except Exception as exc:  # noqa: BLE001
    old_pw_login = False
    print("login error:", type(exc).__name__, exc)
audit = conn.execute("SELECT action, detail FROM audit_log WHERE action LIKE 'operator.%activate' "
                     "ORDER BY id").fetchall()

print(f"deactivate HTTP {r1.status_code}, reactivate HTTP {r2.status_code}, is_active={row[0]}")
print(f"password_hash unchanged across deactivate/reactivate: {row[1] == hash_before}")
print(f"forced-reset columns on operators: {force_cols}")
print(f"pre-deactivation session alive after reactivate: {old_session_alive}")
print(f"old password logs in after reactivate: {old_pw_login}")
print(f"audit rows: {[tuple(a) for a in audit]}")
reproduced = (row[0] == 1 and old_pw_login and row[1] == hash_before and not force_cols)
print(f"RA1_reproduced={reproduced}")
sys.exit(0 if reproduced else 1)

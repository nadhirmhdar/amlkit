"""Lead 2026-12-24: LK1/LK2/LK3 (mlro-user, skeptic) on f3c8227.

LK1: anyone who knows an operator's email can lock that account for
     LOCKOUT_MINUTES with MAX_FAILED_LOGINS wrong passwords (per-account lock,
     auth.py:73-77, 576-583); the real owner's correct password is then refused.
LK2: during the lock the owner sees the same generic "Incorrect email or
     password." as a typo (auth.py:550-556; deliberate per the login docstring).
LK3: with outbound mail unset, the locking attempt on a real verified account
     raises AuthLockedMailUndeliverable (specific text) while an unknown email
     never does -> one-per-lock-window account-existence oracle (auth.py:590-595).

Scratch DB, synthetic org/operator, auth.login() called directly (no HTTP, so
the per-IP / per-account route rate limits are NOT exercised), no network.
Exit 0 when all three reproduce. LOCAL ONLY.
Run: PYTHONPATH=. python repro_lead/lk1_lk3_anonymous_lockout_2026_12_24.py
"""
import logging
import os
import sys
import tempfile
from pathlib import Path

logging.disable(logging.CRITICAL)
for k in ("AMLKIT_SMTP_HOST", "SENDGRID_API_KEY"):
    os.environ.pop(k, None)
db_path = str(Path(tempfile.mkdtemp()) / "lk.db")
os.environ["AMLKIT_DB"] = db_path

from amlkit import auth  # noqa: E402
from amlkit.db import connect, utcnow  # noqa: E402

conn = connect(db_path)
with conn:
    org = conn.execute("INSERT INTO organizations (name, slug, created_at) VALUES ('LK Org','lk-org',?)",
                       (utcnow(),)).lastrowid
    for email in ("mlro1@example.test", "mlro2@example.test"):
        conn.execute(
            "INSERT INTO operators (org_id, name, email, password_hash, role, email_verified_at, created_at)"
            " VALUES (?, ?, ?, ?, 'mlro', ?, ?)",
            (org, email.split("@")[0], email, auth.hash_password("Correct-Horse-9!"), utcnow(), utcnow()))


def attempt(email, pw):
    try:
        auth.login(conn, email, pw, ip="203.0.113.9")
        return "OK"
    except auth.AuthLockedMailUndeliverable as e:
        return "SPECIFIC:" + str(e)[:70]
    except auth.AuthError as e:
        return "GENERIC:" + str(e)


# --- LK3: mail not configured
real = [attempt("mlro1@example.test", "wrong") for _ in range(auth.MAX_FAILED_LOGINS)]
unknown = [attempt("nobody@example.test", "wrong") for _ in range(auth.MAX_FAILED_LOGINS)]
lk3 = real[-1].startswith("SPECIFIC") and all(u.startswith("GENERIC") for u in unknown)
print(f"attempt {auth.MAX_FAILED_LOGINS} real account : {real[-1]}")
print(f"attempt {auth.MAX_FAILED_LOGINS} unknown email: {unknown[-1]}")

# --- LK1/LK2: mail configured (unlock link 'sent'), owner then uses correct password
auth._mail_unlock_link = lambda c, row: "sent"
locks = [attempt("mlro2@example.test", "wrong") for _ in range(auth.MAX_FAILED_LOGINS)]
owner = attempt("mlro2@example.test", "Correct-Horse-9!")
lu = conn.execute("SELECT locked_until FROM operators WHERE email='mlro2@example.test'").fetchone()[0]
print(f"mail configured, attempt {auth.MAX_FAILED_LOGINS}: {locks[-1]}; locked_until={lu}")
print(f"owner with CORRECT password during lock: {owner}")
lk1 = lu is not None and owner.startswith("GENERIC")
lk2 = owner == "GENERIC:Incorrect email or password." and locks[-1] == owner

print(f"LK1_reproduced={lk1} LK2_reproduced={lk2} LK3_reproduced={lk3}")
sys.exit(0 if (lk1 and lk2 and lk3) else 1)

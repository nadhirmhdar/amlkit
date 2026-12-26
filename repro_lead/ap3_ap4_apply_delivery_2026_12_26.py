"""AP3/AP4 (2026-12-26): /apply thanks the visitor identically whether the
quotation notice was sent, not configured, failed, or a honeypot hit.

Exits 0 when the defect reproduces (all three non-'sent' cases redirect to
/apply/thanks, and that page states "The Grovisor team has your details").
Local temp DB only; SMTP is faked to raise; no network.
"""
import os, smtplib, sqlite3, sys, tempfile

tmp = tempfile.mkdtemp()
os.environ["AMLKIT_DB"] = os.path.join(tmp, "t.db")
for v in ("AMLKIT_SMTP_HOST", "AMLKIT_QUOTE_TO", "AMLKIT_REGISTRATION_INVITE_CODE"):
    os.environ.pop(v, None)

from fastapi.testclient import TestClient  # noqa: E402
from amlkit.api.app import app  # noqa: E402

GOOD = {
    "applicant_type": "Single entity", "org_name": "Example Trading LLC",
    "category": "Dealer in precious metals or stones", "jurisdiction": "Dubai",
    "contact_name": "Test Person", "job_title": "MLRO", "email": "test@example.invalid",
    "phone": "+971 4 555 0100", "team_size": "2-5", "customers_per_year": "100-500",
    "screenings_per_month": "100-500", "needs": ["Sanctions and PEP screening"],
    "message": "Synthetic test request.", "consent": "yes",
}

def post(c, **extra):
    c.get("/apply")
    data = {**GOOD, **extra, "csrf_token": c.cookies.get("amlkit_csrf")}
    return c.post("/apply", data=data, follow_redirects=False)

class Boom:
    def __init__(self, *a, **k): raise OSError("synthetic SMTP failure")

results = {}
c = TestClient(app)
r = post(c); results["not_configured"] = r.headers.get("location")
os.environ["AMLKIT_SMTP_HOST"] = "smtp.invalid"
orig = smtplib.SMTP; smtplib.SMTP = Boom
try:
    r = post(c); results["failed"] = r.headers.get("location")
finally:
    smtplib.SMTP = orig; os.environ.pop("AMLKIT_SMTP_HOST")
r = post(c, company_website="http://bot.example"); results["honeypot"] = r.headers.get("location")
thanks = c.get("/apply/thanks").text
conn = sqlite3.connect(os.environ["AMLKIT_DB"])
rows = conn.execute("SELECT id, email_delivery FROM applications ORDER BY id").fetchall()

for k, v in results.items():
    print(f"{k}: redirect -> {v}")
print("stored rows:", rows)
claim = "has your details" in thanks
print("thanks page claims receipt:", claim)
ok = all(v == "/apply/thanks" for v in results.values()) and claim \
    and [r[1] for r in rows] == ["not_configured", "failed"]
print(f"AP3_AP4_reproduced={ok}")
sys.exit(0 if ok else 1)

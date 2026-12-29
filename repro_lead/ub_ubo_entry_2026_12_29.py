"""UB1-UB4, UB6 and UB3' (rating lag) (2026-12-29): beneficial-owner entry.

UB1: no edit/delete/supersede route for a UBO row (web or mobile).
UB2: add_ubo accepts any control_type (e.g. "wizard").
UB3': adding a UBO (web route = add_ubo + screen) never re-rates the customer:
      a nominee added after onboarding leaves the stored rating at the
      onboarding value while ownership_state() already says nominee_or_bearer.
UB4: the same natural person can be added twice.
UB6: the web route and mobile UboAddRequest cannot pass nationality/birth_date.
UB5 check: the alert queue labels a UBO hit ("beneficial owner of ...").

Exits 0 when UB1, UB2, UB3', UB4 and UB6 all reproduce. Local temp DB only.
"""
import json, os, pathlib, re, sys, tempfile
from datetime import datetime, timezone

tmp = tempfile.mkdtemp()
os.environ["AMLKIT_DB"] = os.path.join(tmp, "t.db")
from amlkit import db  # noqa: E402
from amlkit.cases.manager import add_ubo, onboard, ownership_state  # noqa: E402
from amlkit.match.engine import screen  # noqa: E402

src = pathlib.Path(__file__).resolve().parents[1] / "amlkit"
conn = db.connect(os.environ["AMLKIT_DB"])
now = datetime.now(timezone.utc).isoformat()
conn.execute("INSERT INTO organizations(id,name,slug,created_at) VALUES (1,'Org','org',?)", (now,))
conn.execute("INSERT INTO datasets (key,title,publisher,licence,is_mandatory,last_refresh,entity_count)"
             " VALUES ('un','UN','UN','open',1,?,1)", (db.utcnow(),))  # freshness gate
conn.commit()

res = onboard(conn, org_id=1, reference="L1", full_name="Gulf Trading LLC",
              customer_type="legal", structure="mainland_llc",
              ubos=[{"person_name": "Alice Owner", "ownership_pct": 100.0}])
cid = res["customer_id"] if isinstance(res, dict) else getattr(res, "customer_id", res)
ra = lambda: tuple(conn.execute("SELECT COUNT(*), MAX(id) FROM risk_assessments WHERE customer_id=?", (cid,)).fetchone())
before = ra()
rating_before = conn.execute("SELECT rating, score FROM risk_assessments WHERE id=?", (before[1],)).fetchone()
state_before = ownership_state(conn, cid, 1, "legal")

# What the web route does: add_ubo then screen (routers/ubo.py:67-73)
uid = add_ubo(conn, cid, org_id=1, person_name="Bob Nominee", ownership_pct=None,
              control_type="nominee", actor="t")
screen(conn, "Bob Nominee", org_id=1, trigger="onboarding", customer_id=cid, ubo_id=uid, actor="t")
after = ra()
state_after = ownership_state(conn, cid, 1, "legal")
ub3 = after == before and state_before != state_after
print(f"UB3' risk_assessments before={before} after={after} stored rating={tuple(rating_before)}"
      f" ownership_state {state_before} -> {state_after}")

w = add_ubo(conn, cid, org_id=1, person_name="Carol", ownership_pct=None, control_type="wizard", actor="t")
ub2 = conn.execute("SELECT control_type FROM ubo_links WHERE id=?", (w,)).fetchone()[0] == "wizard"
print("UB2 control_type stored:", "wizard" if ub2 else "rejected")

add_ubo(conn, cid, org_id=1, person_name="Dave Twice", ownership_pct=None, actor="t")
add_ubo(conn, cid, org_id=1, person_name="Dave Twice", ownership_pct=None, actor="t")
n = conn.execute("SELECT COUNT(*) FROM ubo_links WHERE customer_id=? AND person_name='Dave Twice'", (cid,)).fetchone()[0]
ub4 = n == 2
print("UB4 duplicate rows:", n)

web = (src / "api/routers/ubo.py").read_text()
mob = (src / "api/mobile.py").read_text()
routes = re.findall(r'@router\.(\w+)\("([^"]*ubo[^"]*)"', web + mob)
ub1 = all(m == "post" and not re.search(r"(edit|delete|remove|verify)", p) for m, p in routes) and \
    not re.search(r"(UPDATE|DELETE FROM) ubo_links", web + mob)
print("UB1 ubo routes:", routes)
m = re.search(r"class UboAddRequest\(BaseModel\):(.*?)\n\n", mob, re.S)
ub6 = "nationality" not in web and "birth_date" not in web and m and "nationality" not in m.group(1)
print("UB6 web route/UboAddRequest pass nationality or birth_date:", not ub6)
print("UB5 alert queue labels UBO hit:",
      "beneficial owner of" in (src / "web/templates/alerts.html").read_text())

ok = all([ub1, ub2, ub3, ub4, ub6])
print(f"UB1={ub1} UB2={ub2} UB3'={ub3} UB4={ub4} UB6={bool(ub6)} reproduced={ok}")
sys.exit(0 if ok else 1)

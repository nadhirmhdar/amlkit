"""SL1/SL2/SL3 (2026-12-27): alert-ageing KPIs.

SL1: queries.dashboard_kpis counts sla_breaches with status='open' only, so an
     alert waiting 45 days in pending_review (four-eyes) is not a breach.
SL2: alerts_closed_7d counts any row with dispositioned_at in 7 days, and the
     four-eyes *proposal* (cases/review.py) sets dispositioned_at, so a pending
     proposal counts as "closed".
SL3: dashboard_kpis is not referenced by any route, template or mobile endpoint.

Exits 0 when all three reproduce. Local temp DB only; FK checks off on this
connection so alert rows can be inserted without full screening fixtures.
"""
import os, pathlib, re, sys, tempfile
from datetime import datetime, timedelta, timezone

tmp = tempfile.mkdtemp()
os.environ["AMLKIT_DB"] = os.path.join(tmp, "t.db")
from amlkit import db  # noqa: E402
from amlkit.queries import dashboard_kpis  # noqa: E402

conn = db.connect(os.environ["AMLKIT_DB"])
conn.execute("PRAGMA foreign_keys=OFF")
now = datetime.now(timezone.utc)
old = (now - timedelta(days=45)).isoformat()
recent = (now - timedelta(days=1)).isoformat()
conn.execute("INSERT INTO organizations(id,name,slug,created_at) VALUES (1,'Org','org',?)", (now.isoformat(),))
rows = [  # (status, created_at, dispositioned_at)
    ("open", old, None),                 # genuine >30d open
    ("pending_review", old, recent),     # dismissal proposed, waiting 45d for approver
]
for i, (st, ca, da) in enumerate(rows, 1):
    conn.execute(
        "INSERT INTO alerts(id,org_id,screening_id,entity_id,score,score_detail,matched_name,status,dispositioned_at,created_at)"
        " VALUES (?,?,?,?,?,?,?,?,?,?)", (i, 1, 1, 1, 0.9, "{}", "X", st, da, ca))
conn.commit()
k = dashboard_kpis(conn, 1)
print("alerts older than 30d:", len(rows), "| sla_breaches:", k["sla_breaches"],
      "| alerts_closed_7d:", k["alerts_closed_7d"], "(no alert is actually closed)")
sl1 = k["sla_breaches"] == 1
sl2 = k["alerts_closed_7d"] >= 1

src = pathlib.Path(__file__).resolve().parents[1] / "amlkit"
refs = [str(p.relative_to(src.parent)) for p in src.rglob("*") if p.is_file()
        and p.suffix in (".py", ".html", ".js") and p.name != "queries.py"
        and re.search(r"dashboard_kpis|sla_breaches", p.read_text(errors="ignore"))]
print("references outside queries.py:", refs)
sl3 = refs == []
review_src = (src / "cases" / "review.py").read_text()
print("review.py propose sets dispositioned_at:", "dispositioned_by=?, dispositioned_at=?" in review_src)
ok = sl1 and sl2 and sl3
print(f"SL1={sl1} SL2={sl2} SL3={sl3} reproduced={ok}")
sys.exit(0 if ok else 1)

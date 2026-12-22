"""Lead 2026-12-22: FG5 (red-team, skeptic): a refresh that cascade-deletes
customer alerts leaves no record of it that a tenant can see.

Steps (scratch DB, synthetic data, fake adapter, no network):
  1. load 10 entities into a mandatory list;
  2. create an org, a screening and an escalated alert on entity UN-5;
  3. log an org-scoped audit row baseline count;
  4. load a refresh that omits UN-5.

Exit 0 when the defect reproduces: the alert is gone, the only new audit row is
`dataset.refresh` with org_id NULL, its detail carries no removed count / ids,
and no new audit row is scoped to the affected org (loader.py:158-186 on f3c8227).
LOCAL ONLY. Run: PYTHONPATH=. python repro_lead/fg5_cascade_delete_no_trace_2026_12_22.py
"""
import json
import logging
import sys
import tempfile
from pathlib import Path

logging.disable(logging.CRITICAL)

from amlkit.db import connect
from amlkit.ingest.base import SourceEntity
from amlkit.ingest.loader import load

NOW = "2026-12-22T00:00:00+00:00"


class FakeUN:
    key = "un_consolidated"
    title = "Fake UN list (lead repro)"
    publisher = "test"
    source_url = "http://localhost/none"
    licence = "test"
    is_mandatory = True

    def __init__(self, ids):
        self.ids = list(ids)

    def fetch(self):
        return b"x"

    def parse(self, payload):
        for i in self.ids:
            yield SourceEntity(source_id=f"UN-{i}", schema_type="Person",
                               caption=f"Synthetic Person {i}", names=[f"Synthetic Person {i}"])


def one(conn, sql, *a):
    return conn.execute(sql, a).fetchone()[0]


conn = connect(str(Path(tempfile.mkdtemp()) / "fg5.db"))
load(conn, FakeUN(range(10)))
eid = one(conn, "SELECT id FROM entities WHERE source_id='UN-5'")
with conn:
    org = conn.execute("INSERT INTO organizations (name, slug, created_at) VALUES ('Lead Repro Org','lead-repro',?)",
                       (NOW,)).lastrowid
    scr = conn.execute(
        "INSERT INTO screenings (org_id, query_name, trigger, algorithm, threshold, run_at)"
        " VALUES (?, 'Synthetic Person 5', 'onboarding', 'test', 0.8, ?)", (org, NOW)).lastrowid
    alert = conn.execute(
        "INSERT INTO alerts (org_id, screening_id, entity_id, score, score_detail, matched_name, created_at, status)"
        " VALUES (?, ?, ?, 0.95, '{}', 'Synthetic Person 5', ?, 'escalated')", (org, scr, eid, NOW)).lastrowid

max_audit = one(conn, "SELECT COALESCE(MAX(id),0) FROM audit_log")
load(conn, FakeUN([i for i in range(10) if i != 5]))

alert_left = one(conn, "SELECT COUNT(*) FROM alerts WHERE id=?", alert)
new_rows = conn.execute("SELECT action, org_id, detail FROM audit_log WHERE id>? ORDER BY id", (max_audit,)).fetchall()
print("alert rows left:", alert_left)
for r in new_rows:
    print("new audit row:", tuple(r))
org_rows = [r for r in new_rows if r[1] == org]
refresh = [r for r in new_rows if r[0] == "dataset.refresh"]
detail = json.loads(refresh[-1][2]) if refresh and refresh[-1][2] else {}
mentions_removed = any("remov" in k or "delist" in k or "delet" in k for k in detail)
print(f"org_scoped_new_rows={len(org_rows)} refresh_detail_keys={sorted(detail)} mentions_removed={mentions_removed}")

ok = alert_left == 0 and len(org_rows) == 0 and refresh and refresh[-1][1] is None and not mentions_removed
print(f"FG5_no_trace_reproduced={bool(ok)}")
sys.exit(0 if ok else 1)

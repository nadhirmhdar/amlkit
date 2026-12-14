"""Lead 2026-12-14: FG3 / skeptic "alert cascade" adjudication.

Question: when loader.load() drops an entity (ordinary delisting, or a partial
parse = FG3 / L-205), what happens to customer alert records against it?

Steps (scratch DB, synthetic data, fake adapter, no network):
  1. load 100 entities into a mandatory list (un_consolidated);
  2. create a customer, a screening, and an alert on entity UN-50 that has been
     dispositioned (status false_positive) with two four-eyes alert_reviews rows,
     plus a freeze_obligations row and a report linked to the alert;
  3. load a partial parse (3 entities, UN-50 not among them).

Exit 0 when the defect reproduces: the partial load is accepted, the alert row
and its alert_reviews rows are deleted (FK CASCADE, db.py:366 and :428), and the
freeze obligation and report survive with alert_id set to NULL (db.py:740,759).
LOCAL ONLY. Run: PYTHONPATH=. python repro_lead/fg3_refresh_cascades_alert_records_2026_12_14.py
"""
import logging
import sys
import tempfile
from pathlib import Path

logging.disable(logging.CRITICAL)

from amlkit.db import connect
from amlkit.ingest.base import SourceEntity
from amlkit.ingest.loader import load

NOW = "2026-12-14T00:00:00+00:00"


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


conn = connect(str(Path(tempfile.mkdtemp()) / "fg3.db"))
load(conn, FakeUN(range(100)))
eid = one(conn, "SELECT id FROM entities WHERE source_id='UN-50'")

with conn:
    org = conn.execute("INSERT INTO organizations (name, slug, created_at) VALUES ('Lead Repro Org','lead-repro',?)",
                       (NOW,)).lastrowid
    cust = conn.execute(
        "INSERT INTO customers (org_id, reference, customer_type, full_name, canonical_key, onboarded_at, created_at, updated_at)"
        " VALUES (?, 'C-1', 'individual', 'Synthetic Person 50', 'synthetic person 50', ?, ?, ?)",
        (org, NOW, NOW, NOW)).lastrowid
    scr = conn.execute(
        "INSERT INTO screenings (org_id, query_name, trigger, algorithm, threshold, run_at) VALUES (?, 'Synthetic Person 50', 'onboarding', 'test', 0.8, ?)",
        (org, NOW)).lastrowid
    alert = conn.execute(
        "INSERT INTO alerts (org_id, screening_id, entity_id, score, score_detail, matched_name, created_at, status)"
        " VALUES (?, ?, ?, 0.95, '{}', 'Synthetic Person 50', ?, 'false_positive')",
        (org, scr, eid, NOW)).lastrowid
    for action in ("propose", "confirm"):
        conn.execute(
            "INSERT INTO alert_reviews (org_id, alert_id, action, status, reason_code, operator, created_at)"
            " VALUES (?, ?, ?, 'false_positive', 'FP_DOB_MISMATCH', 'officer', ?)",
            (org, alert, action, NOW))
    fo = conn.execute(
        "INSERT INTO freeze_obligations (org_id, customer_id, alert_id, obligation_type, risk_category, identified_at, identified_by, status)"
        " VALUES (?, ?, ?, 'sanctions', 'high', ?, 'officer', 'identified')",
        (org, cust, alert, NOW)).lastrowid
    rep = conn.execute(
        "INSERT INTO reports (org_id, customer_id, alert_id, report_type, payload, created_at) VALUES (?, ?, ?, 'STR', '{}', ?)",
        (org, cust, alert, NOW)).lastrowid

print("before: alerts =", one(conn, "SELECT COUNT(*) FROM alerts WHERE id=?", alert),
      "alert_reviews =", one(conn, "SELECT COUNT(*) FROM alert_reviews WHERE alert_id=?", alert),
      "freeze.alert_id =", one(conn, "SELECT alert_id FROM freeze_obligations WHERE id=?", fo),
      "report.alert_id =", one(conn, "SELECT alert_id FROM reports WHERE id=?", rep))

load(conn, FakeUN([0, 1, 2]))  # partial parse, UN-50 omitted
n_ent = one(conn, "SELECT COUNT(*) FROM entities")
n_alert = one(conn, "SELECT COUNT(*) FROM alerts WHERE id=?", alert)
n_rev = one(conn, "SELECT COUNT(*) FROM alert_reviews WHERE alert_id=?", alert)
fo_aid = one(conn, "SELECT alert_id FROM freeze_obligations WHERE id=?", fo)
rep_aid = one(conn, "SELECT alert_id FROM reports WHERE id=?", rep)
n_audit = one(conn, "SELECT COUNT(*) FROM audit_log WHERE action='dataset.refresh'")
print(f"after partial load (3 of 100): entities = {n_ent}, alerts = {n_alert}, alert_reviews = {n_rev}, "
      f"freeze.alert_id = {fo_aid}, report.alert_id = {rep_aid}, dataset.refresh audit rows = {n_audit}")

ok = n_ent == 3 and n_alert == 0 and n_rev == 0 and fo_aid is None and rep_aid is None
print(f"FG3_alert_cascade_reproduced={ok}")
sys.exit(0 if ok else 1)

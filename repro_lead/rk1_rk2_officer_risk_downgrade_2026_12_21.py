"""RK1/RK2 (mlro-user 2026-12-21): one officer can lower a customer's risk rating, including
overriding the nationality-derived FATF country tier, with no MLRO approval.

Part 1 (static): the mobile route PATCH /api/v1/customers/{id}/risk-factors
(api/mobile.py:882-980) has no require_role() call; its only control is a reason of
MIN_DOWNGRADE_REASON (10) characters, checked with len() only.
Part 2 (runtime, service layer the route calls): onboard an IR national (tier derived to
fatf_blacklist by jurisdiction_tier_for_nationalities, manager.py:499), then
reassess_risk(jurisdiction_tier="standard") -- exactly what the route passes -- replaces the
derived tier; the high_risk_jurisdiction EDD trigger and 60 points disappear. Nothing re-derives
the tier from nationality at reassessment (manager.py:2034 takes the override first).

Scratch SQLite only, no network, no app code changed.
Exit 0 when both parts reproduce.
Run from the repo root: PYTHONPATH=. python repro_lead/rk1_rk2_officer_risk_downgrade_2026_12_21.py
"""
import inspect
import json
import sys
import tempfile
from pathlib import Path

from amlkit.api import mobile
from amlkit.cases import manager
from amlkit.db import connect
from amlkit.ingest import loader
from amlkit.ingest.base import SourceEntity

# ---- Part 1: static ----
src = inspect.getsource(mobile.api_customer_update_risk_factors)
no_role_gate = "require_role" not in src and "operator_role" not in src
length_only = "len(reason) < MIN_DOWNGRADE_REASON" in src
print(f"P1 route_has_role_gate={not no_role_gate} reason_check_is_length_only={length_only} "
      f"MIN_DOWNGRADE_REASON={mobile.MIN_DOWNGRADE_REASON}")
p1 = no_role_gate and length_only


# ---- Part 2: runtime ----
class _UN:
    key = "un_sc_sanctions"
    title = publisher = key
    source_url = "https://example.invalid"
    licence = "test"
    is_mandatory = True

    def fetch(self):
        return b"x"

    def parse(self, payload):
        yield SourceEntity(source_id="UN0", schema_type="Person", caption="Unrelated Listed Person",
                           names=[], countries=[], birth_date=None, gender=None, topics=["sanction"],
                           programs=[], identifiers=[], listed_at=None, raw={})


path = Path(tempfile.mkdtemp(prefix="lead1221_")) / "rk.db"
conn = connect(str(path))
conn.execute("INSERT INTO organizations (id, name, slug, status, created_at)"
             " VALUES (1,'T1','t1','active','2026-01-01')")
conn.commit()
loader.load(conn, _UN())
ir = conn.execute("SELECT list_type FROM fatf_countries WHERE country_code='IR'").fetchone()
print(f"P2 fatf_countries IR={ir[0] if ir else None}")

cid = manager.onboard(conn, org_id=1, reference="RK-1", full_name="Test Customer Kamali",
                      nationality="IR", sector="real_estate").customer_id
conn.commit()


def latest():
    r = conn.execute("SELECT rating, score, factors, next_review FROM risk_assessments"
                     " WHERE customer_id=? ORDER BY id DESC LIMIT 1", (cid,)).fetchone()
    return r["rating"], r["score"], json.loads(r["factors"])["jurisdiction"]["value"], r["next_review"]


before = latest()
print(f"P2 after onboarding (caller passed tier=standard): rating={before[0]} score={before[1]} "
      f"tier={before[2]} next_review={before[3]}")
after_a = manager.reassess_risk(conn, cid, 1, actor="officer", jurisdiction_tier="standard")
conn.commit()
after = latest()
print(f"P2 after reassess_risk(jurisdiction_tier='standard'): rating={after[0]} score={after[1]} "
      f"tier={after[2]} next_review={after[3]} requires_edd={after_a.requires_edd}")
p2 = before[2] == "fatf_blacklist" and after[2] == "standard" and after[1] < before[1]
print(f"P2 nationality-derived tier overridden={p2}; next_review carried forward={before[3] == after[3]}")
print(f"RK1_no_role_gate={p1} RK2_tier_override={p2}")
sys.exit(0 if (p1 and p2) else 1)

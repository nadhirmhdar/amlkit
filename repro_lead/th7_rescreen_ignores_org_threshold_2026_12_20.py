"""TH7 (lead L-231, 2026-12-20): every rescreen ignores the org's configured alert threshold.

rescreen_all() (match/engine.py:542) defaults threshold=DEFAULT_THRESHOLD (0.85) and none of its
three callers pass the org's value: scheduler.py:132 and :226 (post-refresh, every org) and
screening.py:287 (MLRO "Re-screen now" button). Onboarding, ad-hoc screening and UBO add DO pass
queries.org_alert_threshold_or_default(). Consequences:
  A) an org that set a STRICTER threshold (e.g. 0.75) gets list-update rescreens at 0.85, so a
     near-match scoring 0.80 against a newly listed person is never alerted on existing customers;
  B) (refutes skeptic 12-20 "what the team missed") a WEAKER threshold (1.0) does not weaken the
     rescreen: a customer cleared at onboarding under 1.0 is caught by the next rescreen even if the
     org threshold is still 1.0. This bounds TH4's gap by the refresh cadence.

Scratch SQLite only, no network, no app code changed.
Exit 0 when both A and B reproduce (i.e. rescreen does not use the org threshold).
Run from the repo root: PYTHONPATH=. python repro_lead/th7_rescreen_ignores_org_threshold_2026_12_20.py
"""
import sys
import tempfile
from pathlib import Path

from amlkit import queries
from amlkit.cases import manager
from amlkit.db import connect, set_org_alert_threshold
from amlkit.ingest import loader
from amlkit.ingest.base import SourceEntity
from amlkit.match.cache import invalidate
from amlkit.match.engine import rescreen_all
from amlkit.match.scorer import score_entity

LISTED = "Mohammed Ali Hassan Al-Rashid"


class _UN:
    def __init__(self, captions):
        self.captions = captions

    key = "un_sc_sanctions"
    title = publisher = key
    source_url = "https://example.invalid"
    licence = "test"
    is_mandatory = True

    def fetch(self):
        return b"x"

    def parse(self, payload):
        for i, cap in enumerate(self.captions):
            yield SourceEntity(source_id=f"UN{i}", schema_type="Person", caption=cap, names=[],
                               countries=[], birth_date=None, gender=None, topics=["sanction"],
                               programs=[], identifiers=[], listed_at=None, raw={})


def alerts(conn, cid):
    return conn.execute("SELECT COUNT(*) FROM alerts a JOIN screenings s ON s.id=a.screening_id"
                        " WHERE s.customer_id=?", (cid,)).fetchone()[0]


path = Path(tempfile.mkdtemp(prefix="lead1220_")) / "th7.db"
conn = connect(str(path))
for oid in (1, 2):
    conn.execute("INSERT INTO organizations (id, name, slug, status, created_at)"
                 " VALUES (?,?,?,'active','2026-01-01')", (oid, f"T{oid}", f"t{oid}"))
conn.commit()
loader.load(conn, _UN(["Unrelated Listed Person"]))  # list before the new designation

# A) stricter org threshold 0.75; existing customer, then a new UN listing scoring 0.80 against
#    them; the post-refresh rescreen (run at 0.85) raises nothing.
q_a = "Mohammed Al-Rashid"
s_a = score_entity(q_a, [LISTED]).score
set_org_alert_threshold(conn, 1, 0.75)
conn.commit()
thr1 = queries.org_alert_threshold_or_default(conn, 1)
cid_a = manager.onboard(conn, org_id=1, reference="A-1", full_name=q_a, threshold=thr1).customer_id
conn.commit()
a_onboard = alerts(conn, cid_a)
loader.load(conn, _UN(["Unrelated Listed Person", LISTED]))  # list update adds the designation
invalidate()  # as scheduler.refresh() does after loading (scheduler.py:123)
out_a = rescreen_all(conn, 1, actor="lead-repro")  # exactly how scheduler.py / screening.py call it
conn.commit()
a_alerts = alerts(conn, cid_a)
a_thr_rec = conn.execute("SELECT threshold FROM screenings WHERE customer_id=? AND trigger='list_update'",
                         (cid_a,)).fetchone()[0]
print(f"A screenings.threshold recorded for the list_update rescreen={a_thr_rec}")
print(f"A org_threshold={thr1} score={s_a:.3f} alerts_at_onboard={a_onboard} rescreen={out_a} "
      f"alerts_after_rescreen={a_alerts}")
# control: the same rescreen given the org's threshold does alert
ctl = rescreen_all(conn, 1, threshold=thr1, actor="lead-repro-control")
conn.commit()
print(f"A control rescreen_all(threshold={thr1}) -> {ctl} alerts={alerts(conn, cid_a)}")
a_repro = thr1 <= s_a < 0.85 and a_onboard == 0 and a_alerts == 0 and ctl["alerts"] > 0

# B) weaker org threshold 1.0; onboarding (passes org threshold) clears, rescreen at 1.0 still alerts.
q_b = "Mohammed Ali Al-Rashid"
s_b = score_entity(q_b, [LISTED]).score
set_org_alert_threshold(conn, 2, 1.0)
conn.commit()
thr2 = queries.org_alert_threshold_or_default(conn, 2)
cid_b = manager.onboard(conn, org_id=2, reference="B-1", full_name=q_b, threshold=thr2).customer_id
conn.commit()
b_onboard = alerts(conn, cid_b)
out_b = rescreen_all(conn, 2, actor="lead-repro")
conn.commit()
b_after = alerts(conn, cid_b)
print(f"B org_threshold={thr2} score={s_b:.3f} alerts_at_onboard={b_onboard} "
      f"rescreen={out_b} alerts_after_rescreen={b_after}")
b_repro = b_onboard == 0 and b_after > 0

print(f"A_stricter_threshold_ignored={a_repro} B_weaker_threshold_ignored={b_repro}")
sys.exit(0 if (a_repro and b_repro) else 1)

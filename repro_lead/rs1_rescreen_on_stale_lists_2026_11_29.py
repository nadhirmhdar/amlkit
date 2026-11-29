"""RS1 (mlro-user 2026-11-29, skeptic CONFIRMED by code read): manual bulk rescreen
(POST /admin/rescreen -> match.engine.rescreen_all) has no freshness check. On lists that
datasets_fresh() reports stale it still runs, returns the same outcome shape as on fresh lists
(no staleness key), and the route's flash/audit carry no list age.

Scratch SQLite only, no network, no app code changed.
Exit 0 when: datasets_fresh() is False, rescreen_all() still screens the customer with no
stale/fresh key in its outcome, and neither rescreen_all nor the /admin/rescreen route source
mentions freshness.
Run from the repo root: PYTHONPATH=. python repro_lead/rs1_rescreen_on_stale_lists_2026_11_29.py
"""
import sys
import tempfile
from pathlib import Path

from amlkit.cases import manager
from amlkit.db import connect
from amlkit.ingest import loader
from amlkit.ingest.base import SourceEntity
from amlkit.match import engine


class _Adapter:
    key = title = publisher = "un_sc_sanctions"
    source_url = "https://example.invalid"
    licence = "test"
    is_mandatory = True

    def fetch(self):
        return b"rs1"

    def parse(self, payload):
        yield SourceEntity(source_id="e1", schema_type="Person", caption="Ahmed Hassan Ali", names=[],
                           countries=[], birth_date=None, gender=None, topics=["sanction"],
                           programs=[], identifiers=[], listed_at=None, raw={})


path = Path(tempfile.mkdtemp(prefix="lead1129_")) / "rs1.db"
conn = connect(str(path))
conn.execute("INSERT INTO organizations (id, name, slug, status, created_at) VALUES (1,'T','t','active','2026-01-01')")
conn.commit()
loader.load(conn, _Adapter())
manager.onboard(conn, org_id=1, reference="RS1-1", full_name="Zainab Omar Khalid", nationality="AE")
conn.commit()

fresh_outcome = engine.rescreen_all(conn, 1, actor="lead")
with conn:
    conn.execute("UPDATE datasets SET last_refresh='2026-01-01T00:00:00+00:00'")
fresh = loader.datasets_fresh(conn)
stale_outcome = engine.rescreen_all(conn, 1, actor="lead")
conn.commit()
print(f"RS1 datasets_fresh after backdating: {fresh}")
print(f"RS1 rescreen_all on fresh lists: {fresh_outcome}")
print(f"RS1 rescreen_all on stale lists: {stale_outcome}")
same_keys = set(fresh_outcome) == set(stale_outcome)
stale_key = any("stale" in k or "fresh" in k or "age" in k for k in stale_outcome)

root = Path(__file__).resolve().parent.parent / "amlkit"
route = (root / "api/routers/screening.py").read_text().split('@router.post("/admin/rescreen")')[1].split("\n@router")[0]
fn = (root / "match/engine.py").read_text().split("def rescreen_all(")[1].split("\ndef ")[0]
# Look for real freshness calls, not words: the route docstring says "without refreshing".
_calls = ("datasets_fresh", "staleness_report", "StaleDatasets", "lists_stale")
static = {
    "/admin/rescreen route checks freshness": any(c in route for c in _calls),
    "rescreen_all checks freshness": any(c in fn for c in _calls),
}
print(f"RS1 same outcome keys fresh vs stale={same_keys}; stale/fresh key in outcome={stale_key}")
print(f"RS1 static checks: {static}")

reproduced = (not fresh) and stale_outcome.get("screened", 0) >= 1 and same_keys and not stale_key \
    and not any(static.values())
print(f"RS1 rescreen runs on stale lists with no staleness signal={reproduced}")
sys.exit(0 if reproduced else 1)

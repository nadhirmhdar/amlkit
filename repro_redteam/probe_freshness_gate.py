"""Red-team 2026-12-12: loader.datasets_fresh() gate behind onboarding. Is onboarding allowed when ONE mandatory screenable list (UN) is fresh but the other (EOCN, the UAE local terrorist list) is stale or empty? Function level, scratch DB. Run with AMLKIT_SRC=<checkout of origin/master>. LOCAL ONLY."""
import os, sys, tempfile, logging
from pathlib import Path
from datetime import datetime, timedelta, timezone
ROOT = Path(os.environ.get("AMLKIT_SRC") or Path(__file__).resolve().parent.parent); sys.path.insert(0, str(ROOT)); logging.disable(logging.CRITICAL)
from amlkit.db import connect
from amlkit.ingest.loader import datasets_fresh, staleness_report
conn = connect(str(Path(tempfile.mkdtemp())/"s.db"))
cols = [r[1] for r in conn.execute("pragma table_info(datasets)")]
print("datasets columns:", cols)
from amlkit.ingest.eocn import EOCNLocalTerroristListAdapter as _E
from amlkit.ingest.un import UNSanctionsAdapter as _U
for ad in (_E(), _U()):
    base = {"key": ad.key, "title": getattr(ad, "title", ad.key), "publisher": getattr(ad, "publisher", ""), "source_url": getattr(ad, "source_url", ""), "licence": getattr(ad, "licence", ""), "is_mandatory": 1, "entity_count": 0, "max_age_hours": getattr(ad, "max_age_hours", 24)}
    row = {k: v for k, v in base.items() if k in cols}
    for c in conn.execute("pragma table_info(datasets)").fetchall():
        if c[3] and c[4] is None and c[1] not in row and c[1] != "id": row[c[1]] = "x"
    conn.execute(f"insert or replace into datasets ({','.join(row)}) values ({','.join('?'*len(row))})", list(row.values()))
conn.commit()
print("mandatory datasets:", [tuple(r) for r in conn.execute("select key, is_mandatory, max_age_hours from datasets where is_mandatory=1")])
now = datetime.now(timezone.utc)
def setds(key, count, age_h):
    ts = (now - timedelta(hours=age_h)).isoformat()
    n = conn.execute("update datasets set entity_count=?, last_refresh=? where key=?", (count, ts, key)).rowcount
    if n == 0: print("  (dataset row missing:", key, ")")
    conn.commit()
keys = [r[0] for r in conn.execute("select key from datasets where is_mandatory=1 and key not like 'fatf%'")]
print("screenable mandatory keys:", keys)
def case(label, **spec):
    for k in keys: setds(k, *spec.get(k, (0, 9999)))
    breach = [d["key"] for d in staleness_report(conn) if d["breach"] and d["mandatory"]]
    print(f" datasets_fresh={datasets_fresh(conn)!s:5s} stale-breach list={breach}  <- {label}")
if len(keys) >= 2:
    a, b = keys[0], keys[1]
    case("both fresh", **{a: (1000, 1), b: (1000, 1)})
    case(f"{a} fresh, {b} STALE (1000 h old)", **{a: (1000, 1), b: (1000, 1000)})
    case(f"{a} fresh, {b} EMPTY (0 entities)", **{a: (1000, 1), b: (0, 1)})
    case(f"{b} fresh, {a} STALE", **{a: (1000, 1000), b: (1000, 1)})
    case("both stale", **{a: (1000, 1000), b: (1000, 1000)})

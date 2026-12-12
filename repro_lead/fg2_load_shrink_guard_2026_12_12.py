"""Lead 2026-12-12: FG2 adjudication (red-team FG2 vs skeptic).

Checks, against the checked-out amlkit/ tree, with a fake adapter and a scratch DB:
  (a) zero-entity parse -> load() raises AdapterError and keeps existing data
      (skeptic: the zero guard exists, so red-team's "wipe" is refuted);
  (b) partial parse (1 of 100 entities) -> load() accepts it, deletes the other 99,
      and stamps a fresh last_refresh (the residual "no shrink guard" defect);
  (c) the resulting 1-entity mandatory list raises no staleness breach.

Exit 0 when (a) holds AND (b) reproduces, i.e. the residual partial-parse defect
is present. LOCAL ONLY: no network, synthetic data.
Run: PYTHONPATH=. python repro_lead/fg2_load_shrink_guard_2026_12_12.py
"""
import logging
import sys
import tempfile
from pathlib import Path

logging.disable(logging.CRITICAL)

from amlkit.db import connect
from amlkit.ingest.base import AdapterError, SourceEntity
from amlkit.ingest.loader import load, staleness_report


class FakeUN:
    key = "un_consolidated"
    title = "Fake UN list (lead repro)"
    publisher = "test"
    source_url = "http://localhost/none"
    licence = "test"
    is_mandatory = True

    def __init__(self, n):
        self.n = n

    def fetch(self):
        return b"x"

    def parse(self, payload):
        for i in range(self.n):
            yield SourceEntity(source_id=f"UN-{i}", schema_type="Person",
                               caption=f"Synthetic Person {i}", names=[f"Synthetic Person {i}"])


def count(conn):
    return conn.execute(
        "SELECT COUNT(*) FROM entities e JOIN datasets d ON d.id=e.dataset_id WHERE d.key='un_consolidated'"
    ).fetchone()[0]


conn = connect(str(Path(tempfile.mkdtemp()) / "fg2.db"))
load(conn, FakeUN(100))
print("initial load: entities =", count(conn))

try:
    load(conn, FakeUN(0))
    zero_guard = False
    print("(a) zero parse: ACCEPTED, entities =", count(conn))
except AdapterError as e:
    zero_guard = count(conn) == 100
    print(f"(a) zero parse: refused ({e}); entities = {count(conn)}")

r = load(conn, FakeUN(1))
after = count(conn)
print(f"(b) partial parse (1 of 100): accepted, entities = {after}, refreshed_at = {r.refreshed_at}")
partial_wipe = after == 1

rep = [d for d in staleness_report(conn) if d["key"] == "un_consolidated"]
breach = rep[0]["breach"] if rep else None
print(f"(c) staleness_report breach for un_consolidated = {breach}")

print(f"FG2_zero_guard_present={zero_guard} FG2_partial_parse_wipe={partial_wipe} no_breach={breach is False}")
ok = zero_guard and partial_wipe
print(f"FG2_residual_reproduced={ok}")
sys.exit(0 if ok else 1)

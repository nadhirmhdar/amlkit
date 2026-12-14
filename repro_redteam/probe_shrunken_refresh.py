"""Red-team 2026-12-14: loader.load() with a SHRUNKEN source list (1000 entities, then 3). Zero is refused; is a partial parse accepted, and do customer alerts on delisted entities cascade away? Scratch DB, fake adapter. Run with AMLKIT_SRC=<checkout of origin/master>. LOCAL ONLY."""
import os, sys, tempfile, logging
from pathlib import Path
ROOT = Path(os.environ.get("AMLKIT_SRC") or Path(__file__).resolve().parent.parent); sys.path.insert(0, str(ROOT)); logging.disable(logging.CRITICAL)
from amlkit.db import connect
from amlkit.ingest import loader
from amlkit.ingest.base import SourceEntity, AdapterError
conn = connect(str(Path(tempfile.mkdtemp())/"s.db"))
class A:
    key = "un_consolidated"; title = "UN"; publisher = "UN"; source_url = "https://example.invalid"; licence = "test"; is_mandatory = True
    def __init__(self, n, tag): self.n = n; self.tag = tag
    def fetch(self): return f"{self.tag}-{self.n}".encode()
    def parse(self, payload):
        for i in range(self.n):
            yield SourceEntity(source_id=f"E{i}", schema_type="Person", caption=f"Test Person {i}", names=[], countries=[], birth_date=None, gender=None, topics=["sanction"], programs=[], identifiers=[], listed_at=None, raw={})
def count(): return conn.execute("select count(*) from entities").fetchone()[0], conn.execute("select entity_count from datasets where key='un_consolidated'").fetchone()[0]
for n, tag in ((1000, "full"), (0, "empty"), (3, "partial")):
    try: loader.load(conn, A(n, tag)); print(f" load({n:4d} entities) accepted -> entities in DB, dataset.entity_count = {count()}")
    except AdapterError as e: print(f" load({n:4d} entities) REFUSED: {e} -> {count()}")
print("staleness breach after the partial load:", [d["key"] for d in loader.staleness_report(conn) if d["breach"]])

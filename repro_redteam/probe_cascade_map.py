"""Red-team 2026-12-18: map every foreign key that points at entities or alerts and its ON DELETE action, so we know what vanishes when loader.load() removes an entity (FG4). Schema only, scratch DB. Run with AMLKIT_SRC=<checkout of origin/master>. LOCAL ONLY."""
import os, sys, tempfile, logging
from pathlib import Path
ROOT = Path(os.environ.get("AMLKIT_SRC") or Path(__file__).resolve().parent.parent); sys.path.insert(0, str(ROOT)); logging.disable(logging.CRITICAL)
from amlkit.db import connect
conn = connect(str(Path(tempfile.mkdtemp())/"s.db"))
tables = [r[0] for r in conn.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'")]
for target in ("entities", "alerts"):
    print(f"== tables with a foreign key to {target}")
    for t in tables:
        for fk in conn.execute(f"pragma foreign_key_list({t})"):
            if fk["table"] == target: print(f"  {t}.{fk['from']} -> {target}.{fk['to']}  ON DELETE {fk['on_delete']}")
print("== triggers on alerts / entities:", [r[0] for r in conn.execute("select name from sqlite_master where type='trigger' and (tbl_name in ('alerts','entities'))")])

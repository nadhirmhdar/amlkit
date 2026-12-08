"""ED3/ED4/ED5 repro (lead, 2026-12-08). Temp SQLite + in-process app routes only.

ED3: no route or manager function lets an operator correct a customer's
     name / birth_date / nationality after onboarding.
ED4: EXIT_REASONS has no 'recorded in error / duplicate' code.
ED5: onboarding the same name + DOB under a second reference succeeds with
     no duplicate signal -> two active records.
Exit 0 = all three reproduce.  Run: PYTHONPATH=. python repro_lead/<this>.py
"""
import os, re, sys, tempfile

tmp = tempfile.mkdtemp()
os.environ["AMLKIT_DB"] = os.path.join(tmp, "ed3.db")
from amlkit import db  # noqa: E402
from amlkit.cases import manager  # noqa: E402
from amlkit.api.app import app  # noqa: E402

# ED3: every customer write route, web + mobile
def _walk(routes, prefix=""):
    for r in routes:
        sub = getattr(r, "original_router", None) or (r if hasattr(r, "routes") and not hasattr(r, "methods") else None)
        if sub is not None and sub is not app.router:
            yield from _walk(sub.routes)  # included route paths already carry the prefix
        elif getattr(r, "methods", None):
            yield prefix + r.path, r.methods

all_routes = list(_walk(app.routes))
print("routes walked:", len(all_routes))
writes = sorted({(m, p) for p, ms in all_routes for m in ms
                 if m in ("POST", "PUT", "PATCH") and re.search(r"/customers/\{[a-z_]+\}", p)})
for w in writes:
    print("customer write route:", *w)
edit_like = [w for w in writes if re.search(r"(edit|update|correct|details|identity)$", w[1])]
mgr_funcs = [n for n in dir(manager) if re.search(r"(edit|update|correct)_customer", n)]
ed3 = len(writes) > 0 and not edit_like and not mgr_funcs
print(f"ED3 edit-like routes={edit_like} manager funcs={mgr_funcs} -> reproduced={ed3}")

# ED4
ed4 = not any(re.search(r"error|duplicate|mistake", k + v, re.I) for k, v in manager.EXIT_REASONS.items())
print(f"ED4 exit reasons={list(manager.EXIT_REASONS)} -> reproduced={ed4}")

# ED5
conn = db.connect(os.environ["AMLKIT_DB"])
conn.execute("INSERT INTO organizations(name, slug, created_at) VALUES ('ED org','ed-org','2026-12-08T00:00:00Z')")
org_id = conn.execute("SELECT id FROM organizations").fetchone()[0]
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests"))
from conftest import seed_fresh_dataset  # noqa: E402  (repo's own test helper)
seed_fresh_dataset(conn)
conn.commit()
ids = []
for ref, name in (("EDT-1", "Mohamed Al Rashidd"), ("EDT-1b", "Mohamed Al Rashid")):
    r = manager.onboard(conn, org_id=org_id, reference=ref, full_name=name,
                        birth_date="1980-01-01", nationality="AE")
    ids.append(r)
n = conn.execute("SELECT COUNT(*) FROM customers WHERE org_id=? AND status='active'"
                 " AND birth_date='1980-01-01'", (org_id,)).fetchone()[0]
ed5 = n == 2
print(f"ED5 onboard results={[type(x).__name__ for x in ids]} active same-DOB records={n} -> reproduced={ed5}")
print(f"ED3={ed3} ED4={ed4} ED5={ed5}")
sys.exit(0 if (ed3 and ed4 and ed5) else 1)

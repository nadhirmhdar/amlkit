# HELD: PO1 + PO6 policy versioning (lead, 2026-12-06)

Status: HELD for human review (changes business logic in `amlkit/cases/manager.py`; additive-only rule).
Master: `f3c8227121fbec1d4c3860c63b4a383a4656f975`.
Repro: `repro_lead/po1_po6_policy_versioning_2026_12_06.py` (exit 0 = defect present).

## Evidence (scratch venv, temp SQLite, storage stubbed)
```
PO1 slip upload version=3 current(all)=[(3, 'Other')] current(category=AML_Policy)=[(2, 'AML_Policy')] aml_policy_current_in_main_view=False
PO6 interleaved uploads -> [(1, 'mlro2'), (1, 'mlro1')] error=None
PO1_reproduced=True PO6_reproduced=True
```

## Cause
- PO1: `upload_policy` (`manager.py:2953-2960`) numbers versions with
  `SELECT MAX(version) ... WHERE org_id=? AND title=?`; `list_policies` (`manager.py:2871-2885`)
  groups by title and marks the first row per title `is_current`. Category plays no part,
  so a same-title upload under another category supersedes the AML policy in the main view,
  while the `?category=AML_Policy` filter still shows the old v2 as current (the two views disagree).
  Nothing is deleted: earlier rows stay listed and downloadable, `policy.upload` audits category + version.
- PO6: Python sqlite3 (default isolation) issues `BEGIN` only before the INSERT, so the
  `SELECT MAX` inside `with conn:` takes no write lock; `policy_documents` has no
  `UNIQUE(org_id, title, version)` (`db.py:821-832`). Two concurrent same-title uploads get the same version,
  and `list_policies` would then show two rows with one marked current arbitrarily.

## Proposed diff (recommended: refuse a category change, serialise the version read)
```diff
--- a/amlkit/cases/manager.py
+++ b/amlkit/cases/manager.py
@@ def upload_policy(
-    # Transaction-safe version increment + insert
-    with conn:
-        # Get current max version for this title
-        max_version_row = conn.execute(
-            "SELECT MAX(version) as max_v FROM policy_documents WHERE org_id=? AND title=?",
-            (org_id, title)
-        ).fetchone()
+    # Version increment + insert under a write lock (BEGIN IMMEDIATE) so two
+    # uploads of one title cannot read the same MAX(version).
+    with conn:
+        conn.execute("BEGIN IMMEDIATE")
+        prior = conn.execute(
+            "SELECT category FROM policy_documents WHERE org_id=? AND title=? "
+            "ORDER BY version DESC LIMIT 1",
+            (org_id, title),
+        ).fetchone()
+        if prior is not None and prior["category"] != category:
+            raise ValueError(
+                f"A policy titled '{title}' already exists under {prior['category']}. "
+                "Upload the new version under the same category, or use a different title."
+            )
+        max_version_row = conn.execute(
+            "SELECT MAX(version) as max_v FROM policy_documents WHERE org_id=? AND title=?",
+            (org_id, title)
+        ).fetchone()
```
Notes for the implementer:
- `conn.execute("BEGIN IMMEDIATE")` inside `with conn:` works with the default isolation level
  (sqlite3 does not issue its own BEGIN while a transaction is open); check no caller has an open
  transaction on that connection when calling `upload_policy` (the web/mobile routes call it directly).
- The stored blob is written before the transaction (`store_policy`), so a refused upload leaves an
  orphan file; move the category check above `store_policy` too (cheap read, no lock needed for the
  check itself; keep the locked re-read).
- A `UNIQUE(org_id, title, version)` index would be a belt-and-braces guard but fails to create if PO6
  already produced duplicates in a production DB; run
  `SELECT org_id,title,version,COUNT(*) FROM policy_documents GROUP BY 1,2,3 HAVING COUNT(*)>1`
  first. Not proposed here.
- Alternative for PO1 (if Nadhir prefers): key versions on (title, category) in both functions. Rejected
  as default because two "AML Policy" chains under different categories is more confusing than a refusal.

## Tests to add (tests/test_policies*.py)
1. Same title, different category -> ValueError; list still shows the AML_Policy v2 current.
2. Same title, same category -> v2, v1 archived (unchanged behaviour).
3. Interleaved upload (the repro's connection factory) -> second writer waits/raises `database is locked`
   or gets version 2; never two rows with the same version.

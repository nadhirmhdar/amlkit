# RS1: manual `/admin/rescreen` reports success on stale lists (HELD)

Lead, 2026-11-29, master `f3c8227`. Raised by mlro-user (RS1), CONFIRMED by skeptic (code read) and by
`repro_lead/rs1_rescreen_on_stale_lists_2026_11_29.py` (exit 0).

## Defect
`api/routers/screening.py` `admin_rescreen` (from `@router.post("/admin/rescreen")`) writes the audit row
`system.rescreen_all` with no details and calls `match.engine.rescreen_all()` with no freshness check.
`rescreen_all` returns `{'screened', 'alerts', 'unscreenable'}` whatever the list age. On lists that
`datasets_fresh()` reports stale, the flash is the same "Re-screened N name(s) ..." as on fresh lists.
`rescreen_all`'s docstring calls it the control for the EOCN 24-hour list-update duty, so this is the action
where a missing caveat misleads most.

Scope: the post-refresh automatic rescreen runs only after a successful refresh, so it is not affected.
Existing listed names still hit, so the gap is limited to designations made since the last successful refresh.

## Proposed change (label, do not refuse)
Refusing would stop an MLRO re-screening after a partial refresh, which is still useful. So the proposal labels
the result instead, matching the ST-1 proposal (2026-11-26) for `/screen`.

```diff
--- a/amlkit/api/routers/screening.py
+++ b/amlkit/api/routers/screening.py
@@ def admin_rescreen(
     from ...match.engine import rescreen_all
     from ...db import audit
+    from ...ingest.loader import staleness_report
 
-    audit(db, session.operator_name, "system.rescreen_all", org_id=session.org_id)
+    breached = [d for d in staleness_report(db) if d["breach"]]
+    audit(db, session.operator_name, "system.rescreen_all", org_id=session.org_id,
+          details={"stale_lists": [
+              {"key": d["key"], "hours_since_refresh": d["hours_since_refresh"]} for d in breached]})
 
     try:
         outcome = rescreen_all(db, session.org_id, actor=session.operator_name)
         db.commit()
 
         msg = f"Re-screened {outcome['screened']} name(s) across customers and related parties."
+        if breached:
+            names = ", ".join(d["title"] or d["key"] for d in breached)
+            msg += (f" Warning: {names} not refreshed within the 24-hour window, so designations"
+                    " made since the last refresh are not covered. Refresh the lists, then re-screen.")
```

Check the `audit()` signature for the details keyword before applying (it is called positionally elsewhere).
If the bundle helper `lists_stale()` from the 2026-11-27 DS1 proposal lands first, use it instead of
`staleness_report` here, so onboarding, web `/screen`, mobile `/screen` and rescreen share one definition.

## Tests to add with the change
- Backdate every mandatory dataset, POST `/admin/rescreen` as MLRO, assert the flash contains "not refreshed"
  and the audit row's details list the stale keys.
- Fresh lists: flash has no warning and `stale_lists` is empty.
- Flip `repro_lead/rs1_...py` to expect exit 1.

## Bundle
Land with DS1 + ST-1/SS2 (web + mobile) + MS3 + HP5/MS2 as one "staleness" PR.

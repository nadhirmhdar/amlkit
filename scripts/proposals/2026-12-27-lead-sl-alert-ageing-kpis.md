# SL1/SL2/SL3: alert-ageing KPIs (HELD for human review)

Raised 2026-12-27 by mlro-user (SL1 med, SL2 low, SL3 med); skeptic SL1/SL2 Low, SL3 Medium-Low.
Lead verdict: all three CONFIRMED on master `f3c8227` (`repro_lead/sl1_sl3_alert_ageing_kpis_2026_12_27.py`, exit 0).

## Facts
- `amlkit/queries.py:438-441` `sla_breaches`: `status='open' AND created_at < now-30d`. A `pending_review` alert (four-eyes proposal waiting on a second approver) is never a breach.
- `amlkit/queries.py:444-447` `alerts_closed_7d`: `dispositioned_at >= now-7d` with no status filter; `amlkit/cases/review.py:358-362` (propose) sets `dispositioned_at` when the first operator proposes, so a pending proposal counts as closed.
- `avg_alert_age_days` (`queries.py:418-436`) also uses `status='open'` only.
- `dashboard_kpis` is referenced only by its definition and `tests/test_dashboard_kpis.py` (grep of `amlkit/`); no route, template or mobile endpoint shows it. So SL1/SL2 have no user-facing effect today; SL3 (no ageing view at all) is the real gap.

## Adjudication
SL3 MEDIUM-LOW (product gap: the MLRO has no in-app view of stuck alerts or the four-eyes backlog). SL1, SL2 LOW (latent; they become Medium the moment the function is wired up unfixed). Fix SL1/SL2 *before* or *with* wiring SL3.

## Proposed diff (not applied: changes query logic)
```diff
-    open_alerts = conn.execute(
-        "SELECT created_at FROM alerts WHERE org_id=? AND status='open'",
+    open_alerts = conn.execute(
+        "SELECT created_at FROM alerts WHERE org_id=? AND status IN ('open','pending_review')",
@@
-        "SELECT COUNT(*) c FROM alerts WHERE org_id=? AND status='open' AND created_at < ?",
+        "SELECT COUNT(*) c FROM alerts WHERE org_id=? AND status IN ('open','pending_review') AND created_at < ?",
@@
-        "SELECT COUNT(*) c FROM alerts WHERE org_id=? AND dispositioned_at >= ?",
+        "SELECT COUNT(*) c FROM alerts WHERE org_id=? AND dispositioned_at >= ?"
+        " AND status NOT IN ('open','pending_review')",
```
Plus a separate `pending_review_older_than_days` count, and make the 30-day threshold a parameter (`sla_days: int = 30`).

SL3 (wiring) is a product decision: show the KPIs on `/dashboard` (MLRO) and add an age column to the alert queue. TFS/sanctions alerts should not rely on a 30-day SLA at all (freeze clocks are far shorter; see FZ1 proposal); a per-category threshold or a separate "sanctions alert older than 24h" figure is the better control. Needs Nadhir's decision.

## Tests to add with the fix
Turn the repro into `tests/test_dashboard_kpis.py` cases: a 45-day `pending_review` alert is a breach; a pending proposal is not in `alerts_closed_7d`.

# HELD: alert-threshold governance (TH1, TH2, TH4) and MLRO-chosen passwords (TH3)

Lead, 2026-12-19, master `f3c8227`. HELD for Nadhir: it changes route logic (rule 3).
Repro: `repro_lead/th1_th2_threshold_ceiling_and_audit_2026_12_19.py` (exit 0 = reproduces).

## Facts (current master)
- Both setters accept `queries.MIN_ALERT_THRESHOLD (0.5) <= x <= 1.0`:
  web `amlkit/api/routers/admin.py:331`, mobile `amlkit/api/mobile.py:1574`. MLRO-only.
- Engine keeps a hit only when `score >= threshold` (`amlkit/match/engine.py:315`). No review band.
- "Mohammed Ali Al-Rashid" vs listed "Mohammed Ali Hassan Al-Rashid" scores **0.900**:
  hit at the 0.85 default, dropped at any threshold above 0.90.
  Note: the skeptic's suggested 0.95 ceiling would **not** catch this variant.
- Reset branch returns before `audit()` on both routes (`admin.py:325-327`, `mobile.py:1571-1573`).
  Set branch audits `{"threshold": value}` only (`admin.py:336-337`, `mobile.py:1581-1582`).
- No caller of `set_org_alert_threshold` triggers a rescreen (grep: only the two routes).
- Password reset (`admin.py:396-399`, `mobile.py:~1600-1607`) sets an MLRO-chosen password, audit detail `None`;
  there is no must-change column in `db.py`.

## Proposed diff (option A, smallest)
```diff
# amlkit/queries.py
 MIN_ALERT_THRESHOLD = 0.5
+MAX_ALERT_THRESHOLD = 0.90   # above this, single-token omissions stop matching (TH1)

# amlkit/api/routers/admin.py  (mirror in mobile.py, 422 instead of flash)
     raw = threshold.strip()
+    previous = queries.org_alert_threshold(db, session.org_id)
     if not raw:
         set_org_alert_threshold(db, session.org_id, None)
+        audit(db, session.operator_name, "org.threshold_set", "organization", session.org_id,
+              {"threshold": None, "previous": previous, "default": DEFAULT_THRESHOLD},
+              org_id=session.org_id)
+        db.commit()
         return back(...)
...
-    if not (queries.MIN_ALERT_THRESHOLD <= value <= 1.0):
+    if not (queries.MIN_ALERT_THRESHOLD <= value <= queries.MAX_ALERT_THRESHOLD):
...
-          {"threshold": value}, org_id=session.org_id)
+          {"threshold": value, "previous": previous}, org_id=session.org_id)
```
Existing orgs already stored above 0.90 keep working (read path unchanged); show them a warning on `/admin`.

## Option B (policy, larger)
Keep 1.0 allowed but require: a typed confirmation when `value > DEFAULT_THRESHOLD`, a banner on screening
pages and a `threshold_raised: true` flag in mobile screen responses, and (optionally) a review band:
hits in `[threshold-0.10, threshold)` stored as low-priority alerts. The review band also softens NT1.

## TH4
On a threshold *decrease*, offer "re-screen all customers now" (calls `engine.rescreen_all(threshold=...)`).
Store `threshold` per alert already exists (`_persist` writes it), so no schema change.

## TH3 (same family as RA1)
Replace "MLRO sets password" with a one-time reset link (reuse `unlock_tokens` pattern), or add
`operators.must_change_password` (additive column) set by reset and cleared by the operator's own change.
Audit detail should carry `{"method": "admin_set"}` at minimum.

## Tests to add
- set 0.95 -> 400/flash; set 0.9 -> 200; blank reset -> one `org.threshold_set` row with `previous`.
- mobile same, 422.

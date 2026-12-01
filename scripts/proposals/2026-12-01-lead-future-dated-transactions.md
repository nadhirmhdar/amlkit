# HELD: future-dated / closed-customer transactions (RX1, RX2, RX4)

Status: HELD for owner review (lead, 2026-12-01). Not applied: the fix touches
business logic in `amlkit/cases/manager.py`, which the routine may not edit.
Master: `f3c8227121fbec1d4c3860c63b4a383a4656f975`.

## Defect
- `cases/manager.py:1090` `occurred_at = occurred_at or utcnow()` has no upper
  bound. Web (`api/routers/alerts.py:77`) and mobile (`api/mobile.py:1071`)
  append `T00:00:00+00:00` and pass the operator's date through.
- `recompute_retention` (`manager.py:148-195`) takes `max(occurred_at)` and
  only ever extends. A 2099-01-01 typo sets `retention_until` to 2109-01-01,
  and no path in the app or `scripts/` shortens it (`extend_closed_retention`
  is also extend-only). `purge_expired` then never reaches the customer:
  over-retention, a data-minimisation (PDPL) exposure.
- `record_transaction` only checks ownership (`manager.py:~1094`), not
  `status`, so a CLOSED customer accepts transactions silently (RX2).
- PLAUSIBLE, not tested: KYT structuring/velocity windows are anchored on
  `occurred_at` (`screening/kyt.py:221-228`, `:286-291`), so a mistyped future
  date also moves that amount out of the aggregation window it belongs in.

Repro: `repro_lead/rx1_future_txn_mobile_http_2026_12_01.py` (mobile HTTP,
closed customer, exit 0 = present) and `repro_skeptic/future_txn_retention.py`
on `routine/2026-12-01-skeptic` (function level).

## Proposed diff (in `record_transaction`, so web and mobile both get it)
```diff
-    occurred_at = occurred_at or utcnow()
+    occurred_at = occurred_at or utcnow()
+    try:
+        _occ = datetime.fromisoformat(occurred_at)
+    except ValueError as exc:
+        raise ValueError("occurred_at must be an ISO date") from exc
+    if _occ.tzinfo is None:
+        _occ = _occ.replace(tzinfo=timezone.utc)
+    if _occ > datetime.now(timezone.utc) + timedelta(days=1):
+        raise ValueError("Transaction date cannot be in the future")
     now = utcnow()
 
     with conn:
-        owned = conn.execute(
-            "SELECT 1 FROM customers WHERE id=? AND org_id=?", (customer_id, org_id)
-        ).fetchone()
+        owned = conn.execute(
+            "SELECT status FROM customers WHERE id=? AND org_id=?", (customer_id, org_id)
+        ).fetchone()
         if owned is None:
             raise ValueError(f"customer {customer_id} not found")
+        on_closed = owned["status"] == "closed"
```
Then, for RX2 (warn, do not block: late-posted items on a closed relationship
are legitimate), add `"customer_closed": on_closed` to the `transaction.record`
audit payload and return it to the routes so the web flash reads "Recorded
against a CLOSED relationship; review for dormant-account activity" and mobile
returns `"customer_closed": true`. Whether to also raise a KYT alert is an owner
decision (see below).

RX4 (optional): have `record_transaction` return the `recompute_retention`
result and add "Retention extended to YYYY-MM-DD" to the flash.

Correction path for already-wrong data (needs a decision): an MLRO-only,
audited "void transaction" that marks the row voided (never deletes), followed
by a retention recompute that is allowed to shorten only when the voided row
was the anchor. Not drafted here; the extend-only invariant is deliberate.

## Tests to add (would fail on master today)
- web + mobile: date tomorrow+2 -> 400 / flash error; today and yesterday accepted.
- closed customer: 200 plus `customer_closed` flag; audit payload carries it.
- retention unchanged after a refused future date.

## Owner decisions
1. Tolerance: today + 1 day (recommended; covers timezone skew) or none.
2. RX2: warn only (recommended) vs. raise a KYT `closed_relationship_activity` alert.
3. Whether to build the audited void path now or later.

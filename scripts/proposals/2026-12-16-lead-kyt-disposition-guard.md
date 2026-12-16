# Proposal (HELD for human review): KYT alert disposition -- close once, note on true positive (KY2, KY3)

Raised by: mlro-user 2026-12-16 (KY2 Medium, KY3 Low). Skeptic: KY2 CONFIRMED Medium-Low, KY3 CONFIRMED Low. Lead: KY2 CONFIRMED at runtime on master `f3c8227`.

## Defect
`amlkit/cases/manager.py:1152-1185` `disposition_transaction_alert`:
- checks only `id` + `org_id` ownership, then `UPDATE transaction_alerts SET status=? ... WHERE id=? AND org_id=?` with no status condition. A closed alert (`true_positive` / `false_positive`) can be re-dispositioned any number of times, by any role, including the officer who closed it. The row keeps only the last decision; earlier decisions survive only in `audit_log` (`transaction_alert.disposition`).
- the note is required only for `false_positive`, and only as a length check (`MIN_DISPOSITION_NOTE = 10`). `true_positive` needs no note.
Same family as F-1 (`2026-11-24-lead-disposition-status-guard.md`) for sanctions alerts: one pass can fix both.

Not in scope here (policy, needs Nadhir): KY1 (no four-eyes on KYT is a stated design choice, `kyt.py:9-15`) and KY4 (no escalate / STR link from a KYT alert).

## Reproduction
`repro_lead/ky2_kyt_alert_redisposition_2026_12_16.py` (scratch DB, real mobile route, officer bearer session). Exit 0 on `f3c8227`:
```
triggered: ['large_cash'] alert_id 1
officer TP, empty note: 200 {"ok":true}
same officer flips closed TP -> FP: 200 {"ok":true}
alert row now: ('false_positive', 'Seen receipt, fine.', 'Omar Officer')
audit rows: 2
KY2_reproduced=True
```

## Proposed diff (not applied)
```diff
@@ def disposition_transaction_alert(
     if status not in ("true_positive", "false_positive"):
         raise ValueError(f"invalid disposition status: {status!r}")
-    if status == "false_positive" and len((note or "").strip()) < MIN_DISPOSITION_NOTE:
+    if len((note or "").strip()) < MIN_DISPOSITION_NOTE:
         raise ValueError(
-            "Closing an alert as a false positive needs a note of at least "
+            "Closing an alert needs a note of at least "
             f"{MIN_DISPOSITION_NOTE} characters explaining why."
         )
@@
-        conn.execute(
+        cur = conn.execute(
             """UPDATE transaction_alerts
                SET status=?, disposition=?, dispositioned_by=?, dispositioned_at=?
-               WHERE id=? AND org_id=?""",
+               WHERE id=? AND org_id=? AND status='open'""",
             (status, (note or "").strip() or None, actor, now, alert_id, org_id),
         )
+        if cur.rowcount == 0:
+            raise ValueError(f"transaction alert {alert_id} is already closed")
```
Reopening (if wanted) should be a separate MLRO-only action with a mandatory reason and its own audit action (`transaction_alert.reopen`), so the row never silently changes from a confirmed true positive.

Check callers before landing: web route(s) that call `disposition_transaction_alert` and any tests that re-disposition a closed alert or close as TP with an empty note (`grep -rn disposition_transaction_alert amlkit tests`).

## Tests to add with the fix
- second disposition of a closed alert -> mobile 400 / web flash; row unchanged.
- `true_positive` with empty note -> 400.
- port the repro above (it should then exit 1).

## Severity (lead)
LOW-MEDIUM. Real and cheap to fix; mitigated because every decision is audited with actor, status and note, and KYT alerts are prompts to look closer, not designation decisions.

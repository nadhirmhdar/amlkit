# FZ1: an "escalated" sanctions alert is terminal and never creates a freeze obligation (HELD)

Status: HELD for Nadhir. Touches `amlkit/cases/review.py` (business logic) and
`amlkit/web/templates/_macros.html`, so the lead may not apply it.
Raised by mlro-user 2026-12-11 (High), widened by skeptic (Medium-High).
Lead verdict: CONFIRMED at runtime on `f3c8227`, severity HIGH.
Repro: `PYTHONPATH=. python repro_lead/fz1_escalated_no_freeze_2026_12_11.py` (exit 0 = defect present).

## What happens on master

1. Officer proposes `false_positive` on a UN / EOCN hit -> `pending_review` (four-eyes).
2. The pending card (`_macros.html:81-99`) offers the second reviewer only
   "Confirm dismissal" or "Override & escalate". The true-positive form is not rendered
   for a pending alert.
3. "Override & escalate" calls `confirm_disposition(agree=False)`, which hard-codes
   `status = "escalated"` (`review.py:450`).
4. `_auto_create_freeze_if_required` returns at `review.py:167` unless the status is
   `true_positive`, so no `freeze_obligations` row, no 24h clock, no CNMR path.
5. `propose_disposition` refuses any alert not `open`/`pending_review`
   (`review.py:315-320`), so the MLRO can never move it to `true_positive` afterwards
   (web, and mobile which calls the same functions, `mobile.py:1439,1464`).
6. The same dead end applies to the "Escalate to MLRO" option on an open alert
   (`_macros.html:111`): `escalated` is final, there is no MLRO inbox for it.
7. Side effects: dashboard/queue counts use `status='open'` only (`queries.py:418,439,1260,1588`)
   and the purge guard treats only `open`/`pending_review` as unresolved
   (`manager.py:874-877`), so an escalated UN hit drops out of every work signal.

The off-UI workaround (POST `/alerts/{id}/disposition` with `true_positive` while the
alert is still pending) works in code but no screen offers it.

## Proposed change (option 1, recommended): escalated is open, not final

```diff
--- a/amlkit/cases/review.py
+++ b/amlkit/cases/review.py
@@ def propose_disposition(
-    if current["status"] not in ("open", PENDING):
+    # "escalated" is a hand-off to the MLRO, not a final outcome (FZ1): an MLRO
+    # must still be able to confirm the match (which creates the freeze) or clear it.
+    if current["status"] not in ("open", PENDING, "escalated"):
         raise ReviewError(
@@
+    if current["status"] == "escalated" and not _is_mlro(conn, operator_id, org_id):
+        raise ReviewError("only an MLRO can decide an escalated alert")
```

- `_is_mlro`: `SELECT role FROM operators WHERE id=? AND org_id=? AND is_active=1`.
- Template: render the disposition form for `alert.status in ('open','escalated')`, with
  the "Escalate to MLRO" option hidden when already escalated; MLRO-only for escalated.
- Override of a staged dismissal on a freeze-scope hit (`freeze_obligation_in_scope`):
  either keep `escalated` (now actionable) or, better, offer a third button
  "Override: confirmed match" that applies `true_positive` and therefore creates the
  obligation in the same transaction.
- Queue/dashboard: count `escalated` with `open` in the "needs action" figures; add
  `escalated` to the purge guard at `manager.py:874-877`.
- Notification: on override and on escalate, notify all active MLROs (also covers FZ2/FZ3).

Option 2 (smaller): make override of a freeze-scope dismissal apply `true_positive`
directly. Fixes the reported path only; plain "Escalate to MLRO" stays a dead end.

## Tests to add

- override of a staged false positive on a `un_consolidated` hit, then MLRO
  `true_positive` -> exactly one freeze obligation;
- officer `escalated` then MLRO `true_positive` -> one obligation; officer attempting it -> refused;
- `escalated` alert counted in open-work figures and blocks `purge_expired`;
- EU/UK/OFAC-only hit escalated then confirmed -> no obligation (scope unchanged).

## Data check for production (Nadhir, read-only)

`SELECT org_id, id, created_at FROM alerts WHERE status='escalated'` joined to the
entity's dataset: any UN/EOCN row there is a confirmed-or-suspected listed person with
no freeze obligation recorded.

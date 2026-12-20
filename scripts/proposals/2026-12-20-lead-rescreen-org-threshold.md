# HELD: rescreens ignore the org alert threshold (L-231 / TH7), 2026-12-20

Status: HELD for human review (touches screening business logic). Master `f3c8227`.
Repro: `repro_lead/th7_rescreen_ignores_org_threshold_2026_12_20.py` (exit 0 = defect present).

## Defect
`rescreen_all()` (`amlkit/match/engine.py:542`) takes `threshold=DEFAULT_THRESHOLD` (0.85).
None of its three callers pass the org's configured value:

- `amlkit/cases/scheduler.py:132` (`refresh()`, after every list refresh, every active org)
- `amlkit/cases/scheduler.py:226` (`refresh_with_progress()`)
- `amlkit/api/routers/screening.py:287` (MLRO "Re-screen now", `/admin/rescreen`)

Onboarding (`customers.py:199`), ad-hoc screening (`screening.py:96`), UBO add (`ubo.py:73`)
and the mobile equivalents (`mobile.py:568/650/1031`) all pass
`queries.org_alert_threshold_or_default()`. So the org threshold governs first-time screening
only; every list-update rescreen runs at 0.85 and records `screenings.threshold = 0.85`.

Runtime (lead repro, scratch DB):
```
A screenings.threshold recorded for the list_update rescreen=0.85
A org_threshold=0.75 score=0.800 alerts_at_onboard=0 rescreen={'screened': 1, 'alerts': 0, ...} alerts_after_rescreen=0
A control rescreen_all(threshold=0.75) -> {'screened': 1, 'alerts': 1, ...} alerts=1
B org_threshold=1.0 score=0.900 alerts_at_onboard=0 rescreen={'screened': 1, 'alerts': 1, ...} alerts_after_rescreen=1
```

- **A (the defect):** a firm that chose a STRICTER threshold (0.75) believes its whole book is
  monitored at 0.75. A new UN designation scoring 0.80 against an existing customer is never
  alerted. The `/admin` threshold control misrepresents what ongoing monitoring does.
- **B (the side effect that is currently protective):** a WEAKER threshold (1.0, TH1) does not
  weaken rescreens. This bounds TH4's gap to the next refresh and refutes the skeptic's
  12-20 claim that TH1 weakens the post-refresh rescreen of the whole book.

## Proposed diff (do NOT land before the TH1 ceiling)
A naive "pass the org threshold" fix would turn B around: an org at 1.0 would then rescreen
its whole book at 1.0. Recommended: rescreen at the stricter of the org value and the default.

```diff
--- a/amlkit/match/engine.py
+++ b/amlkit/match/engine.py
@@ def rescreen_all(
-    conn: sqlite3.Connection, org_id: int, *, threshold: float = DEFAULT_THRESHOLD,
+    conn: sqlite3.Connection, org_id: int, *, threshold: float | None = None,
     actor: str = "system",
 ) -> dict[str, Any]:
@@
+    if threshold is None:
+        from ..queries import org_alert_threshold_or_default
+        # Ongoing monitoring honours a stricter org setting but is never weaker than
+        # the engine default (a raised threshold must not thin out list-update rescreens).
+        threshold = min(org_alert_threshold_or_default(conn, org_id), DEFAULT_THRESHOLD)
     new_alerts = 0
```
No caller changes needed (all three call without `threshold`). If Nadhir prefers strict
consistency (rescreen exactly at the org value), drop the `min()` but only after the TH1
ceiling (<= 0.90) lands.

## Tests to add (`tests/test_rescreen_threshold.py`)
1. Org at 0.75, customer onboarded, new listing scoring 0.80 loaded, cache invalidated,
   `rescreen_all(conn, org)` -> 1 alert; `screenings.threshold == 0.75`.
2. Org at 1.0, near-miss at 0.90 -> `rescreen_all` still alerts (threshold 0.85).
3. Org unset -> threshold 0.85 (unchanged behaviour).
4. Two orgs with different thresholds in one `scheduler.refresh()` -> each recorded correctly.

## Interaction
- Also surface the effective rescreen threshold on `/admin` next to the setting
  ("ongoing monitoring runs at X").
- Pairs with `2026-12-19-lead-threshold-governance.md` (TH1 ceiling, TH2 audit, TH4 rescreen offer).

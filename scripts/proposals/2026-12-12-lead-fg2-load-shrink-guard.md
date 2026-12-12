# L-205 FG2: a partial parse of a mandatory list is accepted and deletes the rest (HELD for human review)

Raised by red-team on 2026-12-12 (FG2). The skeptic narrowed it the same day. Reproduced by the lead with `repro_lead/fg2_load_shrink_guard_2026_12_12.py` (exit 0 on master `f3c8227`).

## What is and is not a defect
- **Refuted: a zero-entity parse cannot wipe a list.** `amlkit/ingest/loader.py:43-44` raises `AdapterError("... no entities parsed; refusing to clear existing data")` before any write. The repro confirms it: 100 entities are kept.
- **Confirmed: a partial parse is accepted.** Example: a source layout change that parses 1 of 100 entries.
  - `load()` deletes every entity not in the payload (`loader.py:158-170`).
  - It then stamps a fresh `last_refresh` with `entity_count=1`.
  - `staleness_report()` (`loader.py:222-250`) reports no breach.
  - `datasets_fresh()` counts the list as fresh.
  - Repro output: `entities = 1`, `breach = False`.
- **Confirmed: an empty mandatory row is not a breach.** A `entity_count == 0` row with a recent `last_refresh` is not flagged by `staleness_report()`. Under the any-one rule (L-180 DS1), another fresh list masks it. In practice the zero guard means this row only arises from direct SQL or a first failed load.

## Proposed diff (behaviour change: needs Nadhir's decision on the threshold)
```diff
--- a/amlkit/ingest/loader.py
+++ b/amlkit/ingest/loader.py
@@ def load(conn, adapter, actor="system"):
     entities = list(adapter.parse(payload))
     if not entities:
         raise AdapterError(f"{adapter.key}: no entities parsed; refusing to clear existing data")
+    # Shrink guard: a mandatory list that loses more than MAX_SHRINK of its
+    # entities in one refresh is far more likely a parser break than a mass
+    # delisting. Keep the old data and fail loudly (records last_error).
+    if adapter.is_mandatory:
+        prev = conn.execute(
+            "SELECT entity_count FROM datasets WHERE key=?", (adapter.key,)
+        ).fetchone()
+        if prev and prev["entity_count"] and len(entities) < prev["entity_count"] * (1 - MAX_SHRINK):
+            raise AdapterError(
+                f"{adapter.key}: parsed {len(entities)} entities, previously "
+                f"{prev['entity_count']}; refusing a >{int(MAX_SHRINK*100)}% shrink"
+            )
```
with `MAX_SHRINK = 0.5` at module level, overridable by an env var, for example `AMLKIT_MAX_LIST_SHRINK`. In `staleness_report()`, set `breach=True` for a mandatory row with `entity_count == 0`.

A real mass delisting above the threshold would then need a manual override, such as a `--allow-shrink` flag on `scripts/refresh.py`. That is the trade-off Nadhir needs to decide.

## Tests to add with the fix
- A 100 → 1 refresh of a mandatory fake adapter raises `AdapterError`, keeps 100 entities and sets `last_error`.
- A 100 → 60 refresh is accepted.
- A non-mandatory adapter is not guarded.
- A mandatory row with zero entities and a fresh timestamp is a breach in `staleness_report`.

## Related
L-180 DS1 (`2026-11-27-lead-freshness-gate-all-mandatory.md`), the gate requiring every mandatory list. Red-team's `2026-12-12-freshness-gate.md` (on `routine/2026-12-12-red-team`) proposes the same two changes. The skeptic's SS2/RS1 bundle covers the same gate on `/screen` and rescreen. Land them together.

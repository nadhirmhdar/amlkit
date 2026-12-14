# HELD: a refresh that removes an entity deletes alert records against it (L-210)

Status: **HELD for Nadhir**. This changes the schema and loader logic, so the routine will not apply it.
Raised by: skeptic 2026-12-14 (on red-team's FG3). Confirmed by the lead at runtime with
`repro_lead/fg3_refresh_cascades_alert_records_2026_12_14.py` (exit 0 on master `f3c8227`).

## Defect
- `amlkit/ingest/loader.py:158-168` runs `DELETE FROM entities WHERE id=?` for every stored entity missing from the new payload.
- `alerts.entity_id` is `REFERENCES entities(id) ON DELETE CASCADE` (`db.py:366`), and `alert_reviews.alert_id` is `ON DELETE CASCADE` (`db.py:428`).
- The result is that one delete removes the alert row **and** both four-eyes review rows, whether the alert was open or already dispositioned. `freeze_obligations.alert_id` and `reports.alert_id` are `ON DELETE SET NULL` (`db.py:740,759`), so those records survive but lose the link to the hit that caused them.
- Only `audit_log` (append-only) keeps a trace.
- Two ways to trigger it:
  1. **Ordinary delisting** (every refresh where a source removes a name). The comment in the code calls this "an acceptable edge case", but it was written about open alerts. It does not cover alerts already closed.
  2. **A partial parse** (FG3 = L-205): one bad refresh deletes alert records for the whole omitted part of the list, and they do not come back after the next good refresh.

Repro output:
```
before: alerts = 1 alert_reviews = 2 freeze.alert_id = 1 report.alert_id = 1
after partial load (3 of 100): entities = 3, alerts = 0, alert_reviews = 0, freeze.alert_id = None, report.alert_id = None, dataset.refresh audit rows = 2
FG3_alert_cascade_reproduced=True
```

## Proposed fix (soft delist, keep the record)
1. Add a migration to `_MIGRATIONS`: `("entities", "delisted_at", "ALTER TABLE entities ADD COLUMN delisted_at TEXT")`.
2. In `loader.load()`, for each removed id:
   - **if any `alerts` row references it**:
     - delete only its `entity_names`, `name_tokens` and `entity_identifiers` rows, so it can no longer be a screening candidate (candidates come from `name_tokens`, `match/engine.py:130-160`);
     - set `delisted_at = now`.
   - **otherwise** keep today's `DELETE`.
   - Record the counts of each in the `dataset.refresh` audit detail (`delisted_kept`, `deleted`).
3. If the source relists the same `source_id`, clear `delisted_at` in the upsert path. That path already finds the row by `source_id`, so names and tokens are re-inserted.
4. Exclude `delisted_at IS NOT NULL` from the following:
   - `_active_datasets` (`engine.py:198`);
   - the entity count in `queries.py:327`;
   - `datasets.entity_count` (it already uses `len(entities)`, so no change is needed there).
5. On the alert and case-file pages, show a "delisted on <date>" badge where `e.delisted_at` is set. The joins already exist at `queries.py:60,512`, `review.py:137`, `manager.py:2004` and `mobile.py:1360`.

Diff sketch for `loader.py`:
```python
removed_ids = [existing[sid] for sid in existing if sid not in incoming_source_ids]
keep = {r[0] for r in conn.execute(
    f"SELECT DISTINCT entity_id FROM alerts WHERE entity_id IN ({','.join('?'*len(removed_ids))})",
    removed_ids)} if removed_ids else set()
for eid in removed_ids:
    if eid in keep:
        for t in ("entity_names", "name_tokens", "entity_identifiers"):
            conn.execute(f"DELETE FROM {t} WHERE entity_id=?", (eid,))
        conn.execute("UPDATE entities SET delisted_at=? WHERE id=? AND delisted_at IS NULL", (now, eid))
    else:
        conn.execute("DELETE FROM entities WHERE id=?", (eid,))
```
(Chunk the `IN` list for more than 900 ids. Check the token table name against `db.py` before applying.)

This is independent of the L-205 shrink guard (`2026-12-12-lead-fg2-load-shrink-guard.md`), and both are needed:
- the shrink guard stops a bad parse from being applied at all;
- this fix stops ordinary delisting from deleting records.

## Tests to add
- Load 100, add an alert with two `alert_reviews`, then reload without that entity. The alert and its reviews remain, `entities.delisted_at` is set, and screening the same name returns no candidate.
- Relist the entity: `delisted_at` is cleared and screening finds it again.
- An entity with no alerts is still hard-deleted, and the audit detail counts are correct.

## Decision needed
- Approve the soft delist.
- Compliance view (no corpus in the repo): do alert records and their review trail fall under the firm's 10-year record-keeping policy? If yes, the current behaviour also matters for CS-27, because a rescreen after a list change can leave no alert record behind.

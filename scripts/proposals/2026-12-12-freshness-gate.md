# 2026-12-12 HELD proposal (not applied; no application code edited)
## FG1: onboarding gate passes when only one mandatory list is fresh
`ingest.loader.datasets_fresh()` returns True as soon as ANY mandatory screenable dataset (`ae_local_terrorists`, `un_consolidated`) is non-empty and inside its max age. Change it to require every mandatory screenable dataset (or add a second helper used by `cases.manager.onboard` and the screening routes), and name the stale one in the `StaleDatasetsError` message.
## FG2: empty refresh is silent
`staleness_report()` does not flag a mandatory dataset with `entity_count == 0` and a recent `last_refresh`, and `loader.load()` deletes every entity missing from the incoming payload with no shrink guard. Refuse (keep the previous data, record `last_error`) when a mandatory adapter returns zero entities, or when the list shrinks by more than a set fraction, and flag `entity_count == 0` as a breach in `staleness_report`.

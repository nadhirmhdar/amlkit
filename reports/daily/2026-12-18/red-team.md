# Red team daily, 2026-12-18 (short: master unchanged)

## Instructions I ran under
Daily routine message (DATE 2026-12-18; shortcut applies when master is unchanged: probe one not-checked area, keep short; local only; push to `routine/2026-12-18-red-team`, never master; final reply = this report). Standing rules win: no production, no /system/*, no secrets, additive only, stop after delivery. GitHub state read with `git ls-remote` only. Schema inspection on a scratch DB against a throwaway worktree of origin/master (removed afterwards).

## Headline: **AMBER**. Master is unchanged; FG4 is wider than reported: removing an entity from a list also destroys the four-eyes review records of its alerts, and detaches freeze obligations and reports from them.

Master: `f3c8227121fbec1d4c3860c63b4a383a4656f975` (same as 2026-11-24 to 12-17). Newest PR still #468; none opened or merged since.

## What I did
Took "cascade behaviour of freeze obligations, review rows and reports" from 2026-12-17's not-checked list. `repro_redteam/probe_cascade_map.py` lists every foreign key to `entities` and `alerts` with its `ON DELETE` action, and the triggers on both tables. Evidence: `evidence/probe_cascade_map_on_f3c8227.txt`. Schema only; I did not delete rows in this run (the 2026-12-17 probe showed the entity-to-alert delete).

## Findings
- **FG4 scope (CONFIRMED from the schema, medium):**
  - `alerts.entity_id -> entities` is `ON DELETE CASCADE`, so an entity removed by `loader.load()` takes its alerts (open and decided) with it.
  - `alert_reviews.alert_id -> alerts` is `ON DELETE CASCADE`, so the four-eyes review records of those alerts are deleted too.
  - `freeze_obligations.alert_id` and `reports.alert_id` are `ON DELETE SET NULL`: the freeze obligation and any STR/report row survive but lose the link to the alert that justified them.
  - No triggers exist on `alerts` or `entities` to block or log these deletions. (The audit log is a separate append-only table and is not affected.)
  - Combined with FG3 (a partial refresh is accepted), one truncated sanctions refresh could remove alerts, their reviews and the evidence link for confirmed matches; the freeze obligation itself would remain.
- **Not exercised:** the actual cascade with review rows and a freeze obligation present (no deletion test this run).
- Held fix: the cascade map is added to `scripts/proposals/2026-12-12-freshness-gate.md` (protect `alert_reviews` as part of FG4: keep the alert with an entity snapshot rather than delete it).

## BLOCKED / not checked
- A runtime cascade test with review rows, a freeze obligation and a report attached; whether purge and retention rules rely on alert rows.
- Whether the mobile app checks the staleness endpoint before trusting `clear`.
- A real proxy chain; real UAE PASS responses; real Stripe live-mode behaviour.
- The `/system/grant-trial` route over HTTP (standing rule).
- PC1/PC1b, BO1, VE1, FG1, FG3, FG4, SC1 and RS1 still open.

## Files / commit
`repro_redteam/probe_cascade_map.py`, `scripts/proposals/2026-12-12-freshness-gate.md` (cascade map added), `reports/daily/2026-12-18/`. Branch `routine/2026-12-18-red-team` (built on the 2026-12-17 branch; no application code touched). Commit SHA: see final reply.

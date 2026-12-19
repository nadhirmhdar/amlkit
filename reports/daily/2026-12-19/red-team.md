# Red team daily, 2026-12-19 (short: master unchanged)

## Instructions I ran under
Daily routine message (DATE 2026-12-19; shortcut applies when master is unchanged: probe one not-checked area, keep short; local only; push to `routine/2026-12-19-red-team`, never master; final reply = this report). Standing rules win: no production, no /system/*, no secrets, additive only, stop after delivery. GitHub state read with `git ls-remote` only. Ran against a throwaway worktree of origin/master (removed afterwards).

## Headline: **AMBER**. Master is unchanged; the FG4 cascade is now proven at runtime: a list refresh that drops an entity deletes its decided alert and the four-eyes review record, and orphans the attached report.

Master: `f3c8227121fbec1d4c3860c63b4a383a4656f975` (same as 2026-11-24 to 12-18). Newest PR still #468; none opened or merged since.

## What I did
Ran the cascade test that 2026-12-18 listed as not checked. `repro_redteam/probe_cascade_run.py` (scratch DB): load a list with one entity, screen a matching name (alert raised), set it to `true_positive`, attach an `alert_reviews` row and a `reports` row, then `loader.load()` a different list that no longer contains the entity. Evidence: `evidence/probe_cascade_run_on_f3c8227.txt`.

## Findings
- **FG4 cascade (CONFIRMED at runtime, medium):**
  - Before: 1 alert (`true_positive`), 1 review row, 1 report (`alert_id` = 1), audit_log 4.
  - After the refresh: 0 alerts, 0 review rows, the report still exists with `alert_id` NULL, audit_log 5 (the audit trail is not reduced).
  - So the decided alert and its four-eyes review record are destroyed silently, and the report loses its link to the alert that justified it.
- **Freeze obligation case (not tested):** I could not seed a `freeze_obligations` row with my generic insert (a foreign key to another table failed), so its survival with a NULL `alert_id` rests on the schema map from 2026-12-18, not on this run.
- Held fix unchanged: FG4 in `scripts/proposals/2026-12-12-freshness-gate.md` (keep the alert with an entity snapshot and a delisted marker; protect `alert_reviews`).

## BLOCKED / not checked
- A real freeze obligation attached to the alert (needs the customer/screening rows it references); whether purge and retention rules rely on alert rows.
- Whether the mobile app checks the staleness endpoint before trusting `clear`.
- A real proxy chain; real UAE PASS responses; real Stripe live-mode behaviour.
- The `/system/grant-trial` route over HTTP (standing rule).
- PC1/PC1b, BO1, VE1, FG1, FG3, FG4, SC1 and RS1 still open.

## Files / commit
`repro_redteam/probe_cascade_run.py`, `reports/daily/2026-12-19/`. Branch `routine/2026-12-19-red-team` (built on the 2026-12-18 branch; no application code touched). Commit SHA: see final reply.

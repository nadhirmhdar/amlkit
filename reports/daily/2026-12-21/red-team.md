# Red team daily, 2026-12-21 (short: master unchanged)

## Instructions I ran under
Daily routine message (DATE 2026-12-21; shortcut applies when master is unchanged: probe one not-checked area, keep short; local only; push to `routine/2026-12-21-red-team`, never master; final reply = this report). Standing rules win: no production, no /system/*, no secrets, additive only, stop after delivery. GitHub state read with `git ls-remote` only. Ran against a throwaway worktree of origin/master (removed afterwards). Purge was a dry run on a scratch DB.

## Headline: **AMBER (carried)**. Master is unchanged; the purge check from 2026-12-20 is now proven at runtime: a list refresh that drops an entity removes the open-alert guard, and a closed customer past retention becomes purgeable.

Master: `f3c8227121fbec1d4c3860c63b4a383a4656f975` (same as 2026-11-24 to 12-20). Newest PR still #468; none opened or merged since.

## What I did
Followed up 2026-12-20's "runtime purge test". `repro_redteam/probe_purge_guard.py` (scratch DB): a closed customer with `retention_until` in 2020, a screening alert raised against a listed entity, `purge_expired(dry_run=True)` before and after `loader.load()` of a list without that entity. Evidence: `evidence/probe_purge_guard_on_f3c8227.txt`.

## Findings
- **Purge guard bypass via FG4 (CONFIRMED at runtime, low-medium):** with the open alert present, the dry run skips the customer (`reasons: ['open_alert']`, 0 purgeable). After the refresh dropped the entity (the alert was cascade-deleted, 0 alerts), the same dry run lists the customer as purgeable (1, no skip reasons). Real purging also needs `AMLKIT_PURGE_ENABLED=true` (off by default) and a closed customer past retention, so exposure is narrow; the effect is that evidence of an unresolved screening match disappears and the customer record can then be purged on schedule.
- **Freeze and report guards (REFUTED as affected):** unchanged from 2026-12-20 (they check by `customer_id`).
- Held fix unchanged: FG4 (keep the alert, snapshot the entity, mark it delisted) also restores this guard.

## BLOCKED / not checked
- Whether the MLRO sees any notice when a refresh deletes alerts; the real (non-dry) purge path.
- A real proxy chain; real UAE PASS responses; real Stripe live-mode behaviour.
- The `/system/grant-trial` route over HTTP (standing rule).
- PC1/PC1b, BO1, VE1, FG1, FG3, FG4, SC1 and RS1 still open.

## Files / commit
`repro_redteam/probe_purge_guard.py`, `reports/daily/2026-12-21/`. Branch `routine/2026-12-21-red-team` (built on the 2026-12-20 branch; no application code touched). Commit SHA: see final reply.

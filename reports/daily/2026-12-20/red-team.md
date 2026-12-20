# Red team daily, 2026-12-20 (short: master unchanged)

## Instructions I ran under
Daily routine message (DATE 2026-12-20; shortcut applies when master is unchanged: probe one not-checked area, keep short; local only; push to `routine/2026-12-20-red-team`, never master; final reply = this report). Standing rules win: no production, no /system/*, no secrets, additive only, stop after delivery. GitHub state read with `git ls-remote` only. Source read of origin/master; nothing executed.

## Headline: **AMBER (carried)**. Master is unchanged; the FG4 alert cascade does not weaken the purge guards for freeze obligations and reports, only the open-alert guard.

Master: `f3c8227121fbec1d4c3860c63b4a383a4656f975` (same as 2026-11-24 to 12-19). Newest PR still #468; none opened or merged since.

## What I did
Took "whether purge and retention rules rely on alert rows" from 2026-12-19's list. Read `_purge_blockers` in `amlkit/cases/manager.py` on origin/master. No probe, no evidence file.

## Findings
- **Freeze and report guards (REFUTED as affected by FG4):** `_purge_blockers` checks `freeze_obligations` and `reports` directly by `customer_id` and `org_id` (`unresolved_freeze`, `unfinalised_report`), not through the alert row. A freeze obligation or unsubmitted report therefore still blocks purging after FG4 nulls its `alert_id`.
- **Open-alert guard (CONFIRMED by reading, low):** `open_alert` joins `alerts` to `screenings`, so an open or pending-review screening alert that was deleted by an entity cascade no longer blocks purging. Effect needs: a closed customer past `retention_until`, purge enabled (`AMLKIT_PURGE_ENABLED`, off by default), and the alert removed by a refresh (FG4). The decided alerts themselves are not purge blockers either way.
- **Retention (not affected):** the retention date comes from closure, transaction and report dates, not from alerts.
- No new held fix: FG4's snapshot-and-keep fix would also keep this guard intact.

## BLOCKED / not checked
- A runtime purge test on a scratch DB; whether a customer's alert deletion by FG4 is visible anywhere to the MLRO (no notification seen in the loader path).
- A real proxy chain; real UAE PASS responses; real Stripe live-mode behaviour.
- The `/system/grant-trial` route over HTTP (standing rule).
- PC1/PC1b, BO1, VE1, FG1, FG3, FG4, SC1 and RS1 still open.

## Files / commit
`reports/daily/2026-12-20/red-team.md` only. Branch `routine/2026-12-20-red-team` (built on the 2026-12-19 branch; no application code touched). Commit SHA: see final reply.

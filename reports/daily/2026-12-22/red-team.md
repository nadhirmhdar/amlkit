# Red team daily, 2026-12-22 (short: master unchanged)

## Instructions I ran under
Daily routine message (DATE 2026-12-22; shortcut applies when master is unchanged: probe one not-checked area, keep short; local only; push to `routine/2026-12-22-red-team`, never master; final reply = this report). Standing rules win: no production, no /system/*, no secrets, additive only, stop after delivery. GitHub state read with `git ls-remote` only. Source read of origin/master; nothing executed.

## Headline: **AMBER (carried)**. Master is unchanged; when a refresh deletes alerts, no tenant sees any record or notice of it, and the code comment justifies the cascade with an assumption that FG3 breaks.

Master: `f3c8227121fbec1d4c3860c63b4a383a4656f975` (same as 2026-11-24 to 12-21). Newest PR still #468; none opened or merged since.

## What I did
Took "whether the MLRO sees any notice when a refresh deletes alerts" from the 2026-12-21 list. Read the delete and audit section of `loader.load()` (`amlkit/ingest/loader.py`) on origin/master. No probe, no evidence file; the deletion itself was shown at runtime on 2026-12-17 and 12-19.

## Findings
- **FG5 (CONFIRMED by reading, low-medium): no visible trace of cascade-deleted alerts.**
  - The only audit row written is `dataset.refresh` with `org_id=None` (shared data) and detail `{entities, names, licence}`. It carries no removed-entity count or ids, and nothing per organisation.
  - No notification is raised for alerts that disappear. The 2026-12-19 run showed the audit log gains only that one row while the alert and its review are gone.
  - An MLRO therefore cannot see from the audit trail or the app that a decided or open match was deleted by a list update.
- **Design assumption (CONFIRMED by reading):** the code comment calls the cascade "an acceptable edge case: if a designation was actively disputed, the compliance officer should have dispositioned it before delisting". It covers deliberate delistings only. It does not hold for a truncated or partial refresh (FG3: 1000 entities replaced by 3 is accepted), and it ignores that decided alerts (`true_positive`, `escalated`) and their reviews are deleted too, not only disputed ones.
- Held fix: FG5 added to `scripts/proposals/2026-12-12-freshness-gate.md` (log removed ids, write org-scoped audit rows for affected alerts, notify the MLRO).

## BLOCKED / not checked
- Real EOCN/UN behaviour on truncated pages (needs fixtures); the real (non-dry) purge path.
- A real proxy chain; real UAE PASS responses; real Stripe live-mode behaviour.
- The `/system/grant-trial` route over HTTP (standing rule).
- PC1/PC1b, BO1, VE1, FG1, FG3, FG4, FG5, SC1 and RS1 still open.

## Files / commit
`reports/daily/2026-12-22/red-team.md`, `scripts/proposals/2026-12-12-freshness-gate.md` (FG5 added). Branch `routine/2026-12-22-red-team` (built on the 2026-12-21 branch; no application code touched). Commit SHA: see final reply.

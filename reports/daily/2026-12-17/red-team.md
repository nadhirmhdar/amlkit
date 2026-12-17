# Red team daily, 2026-12-17 (short: master unchanged)

## Instructions I ran under
Daily routine message (DATE 2026-12-17; shortcut applies when master is unchanged: probe one not-checked area, keep short; local only; push to `routine/2026-12-17-red-team`, never master; final reply = this report). Standing rules win: no production, no /system/*, no secrets, additive only, stop after delivery. GitHub state read with `git ls-remote` only. Ran against a throwaway worktree of origin/master (removed afterwards).

## Headline: **AMBER**. Master is unchanged; rescreening also says nothing when no list is loaded, and a decided true-positive alert is deleted when its entity drops out of a refreshed list.

Master: `f3c8227121fbec1d4c3860c63b4a383a4656f975` (same as 2026-11-24 to 12-16). Newest PR still #468; none opened or merged since.

## What I did
Took "customer rescreen for the same states" from yesterday's list. `repro_redteam/probe_rescreen_stale.py` (scratch DB, one customer named like a test list entity, `rescreen_all()` called directly; the web route only wraps it with a flash message): no datasets, list loaded, entity removed, then a decided-alert check (`true_positive`, then `loader.load()` of a list without that entity). Evidence: `evidence/probe_rescreen_stale_on_f3c8227.txt`.

## Findings
- **RS1 (CONFIRMED at runtime, low-medium): no coverage signal on rescreen.** With no list loaded the summary is `screened=1, alerts=0` and the web flash would read "Re-screened 1 name(s)...". The stored screening row has `datasets_used='[]'`, so the fact is recorded but not shown.
- **FG4 (CONFIRMED at runtime, medium): alerts vanish with their entity.** A new match raised an open alert (1). After the entity was removed from the loaded list and a rescreen ran, open alerts were 0. Separately, an alert set to `true_positive` was gone (0 alerts of any status) after `loader.load()` of a list that did not contain its entity. A genuine delisting may justify closing an alert, but deleting the decided record loses the review trail, and together with FG3 (a truncated refresh accepted) one bad refresh can erase every decided and open match for the removed entities. No freeze obligation existed in this test (0 before and after); I did not test a case where one exists.
- **Audit rows:** not checked here (audit is append-only by trigger and separate from alerts).
- Held fixes: FG4 and RS1 added to `scripts/proposals/2026-12-12-freshness-gate.md` (keep the alert with an entity snapshot and a delisted marker; coverage warning on rescreen).

## BLOCKED / not checked
- A decided alert that has a linked freeze obligation, case notes or four-eyes review rows (cascade behaviour of those tables); whether retention and purge rules rely on alert rows.
- Whether the mobile app checks the staleness endpoint before trusting `clear`.
- A real proxy chain; real UAE PASS responses; real Stripe live-mode behaviour.
- The `/system/grant-trial` route over HTTP (standing rule).
- PC1/PC1b, BO1, VE1, FG1, FG3, SC1 still open.

## Files / commit
`repro_redteam/probe_rescreen_stale.py`, `scripts/proposals/2026-12-12-freshness-gate.md` (FG4, RS1 added), `reports/daily/2026-12-17/`. Branch `routine/2026-12-17-red-team` (built on the 2026-12-16 branch; no application code touched). Commit SHA: see final reply.

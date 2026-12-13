# Red team daily, 2026-12-13 (short: master unchanged)

## Instructions I ran under
Daily routine message (DATE 2026-12-13; shortcut applies when master is unchanged: probe one not-checked area, keep short; local only; push to `routine/2026-12-13-red-team`, never master; final reply = this report). Standing rules win: no production, no /system/*, no secrets, additive only, stop after delivery. GitHub state read with `git ls-remote` only. Source read of origin/master; nothing executed.

## Headline: **AMBER (carried)**. Master is unchanged; yesterday's worry that an empty source page could wipe a sanctions list is REFUTED, which leaves the one-fresh-list gate (FG1) as the real exposure.

Master: `f3c8227121fbec1d4c3860c63b4a383a4656f975` (same as 2026-11-24 to 12-12). Newest PR still #468; none opened or merged since.

## What I did
Followed up "per-adapter behaviour on empty or changed source pages" from the 2026-12-12 not-checked list. Read the zero-result handling in `ingest/loader.py`, `ingest/un.py` and `ingest/eocn.py` on origin/master. No probe, no evidence file.

## Findings
- **FG2 wipe on empty parse (REFUTED):** `loader.load()` raises `AdapterError("<key>: no entities parsed; refusing to clear existing data")` before touching stored entities. The UN adapter also raises `parsed 0 entities`, and the EOCN adapter raises on a payload that does not look like the expected workbook, a failed `.xls`/`.xlsx` parse, or no file ids. So a layout change makes the refresh fail loudly and keeps the old list.
- **FG1 consequence (CONFIRMED by reading, follows from 2026-12-12 runtime result):** because a failed refresh does not advance `last_refresh`, a broken EOCN or UN scraper makes that list drift to stale while the other stays fresh. `datasets_fresh()` stays True, so onboarding continues against the stale list until both go stale; only the staleness banner and the notification warn. This is the realistic path to the screening gap, not a silent wipe. Held fix unchanged: `scripts/proposals/2026-12-12-freshness-gate.md` (FG1; FG2's "refuse empty refresh" half is already implemented, so only the "flag `entity_count == 0` as a breach" part remains).
- **Partial parse (informational, not checked):** a parse that returns some but far fewer entities than before is accepted; there is no shrink guard.

## BLOCKED / not checked
- Real behaviour of the live EOCN and UN pages (no network use, standing rule); a captured-fixture test of a shrunken list.
- A real proxy chain; real UAE PASS responses; real Stripe live-mode behaviour.
- The `/system/grant-trial` route over HTTP (standing rule).
- PC1/PC1b, BO1, VE1 and FG1 still open (see 2026-11-23, 2026-12-09, 2026-12-10, 2026-12-12).

## Files / commit
`reports/daily/2026-12-13/red-team.md` only. Branch `routine/2026-12-13-red-team` (built on the 2026-12-12 branch; no application code touched). Commit SHA: see final reply.

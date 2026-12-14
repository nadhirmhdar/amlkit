# Red team daily, 2026-12-14 (short: master unchanged)

## Instructions I ran under
Daily routine message (DATE 2026-12-14; shortcut applies when master is unchanged: probe one not-checked area, keep short; local only; push to `routine/2026-12-14-red-team`, never master; final reply = this report). Standing rules win: no production, no /system/*, no secrets, no network to the live sources, additive only, stop after delivery. GitHub state read with `git ls-remote` only. Ran against a throwaway worktree of origin/master (removed afterwards).

## Headline: **AMBER**. Master is unchanged; a sanctions refresh that parses far fewer entities than before is accepted without any warning (zero is refused, partial is not).

Master: `f3c8227121fbec1d4c3860c63b4a383a4656f975` (same as 2026-11-24 to 12-13). Newest PR still #468; none opened or merged since.

## What I did
Took the "partial parse / shrink guard" item from 2026-12-13. `repro_redteam/probe_shrunken_refresh.py` (scratch DB, fake adapter for `un_consolidated`) called `loader.load()` three times: 1000 entities, then 0, then 3. Evidence: `evidence/probe_shrunken_refresh_on_f3c8227.txt`.

## Findings
- **FG3 (CONFIRMED at runtime, medium-low): shrunken refresh accepted.** 1000 entities loaded; 0 entities refused (`no entities parsed; refusing to clear existing data`, DB unchanged); 3 entities accepted, leaving 3 entities and `entity_count=3`. The staleness report shows no breach afterwards. `load()` deletes every stored entity missing from the payload, so a source page that parses only a fragment (a truncated download, a table split across pages, a changed layout that still yields a few rows) silently removes the rest of the list from screening until the next good refresh. The code comment notes alerts on a delisted entity cascade away too.
- **Zero-result guard (REFUTED as a gap):** works as 2026-12-13 read.
- **Held fix:** FG3 added to `scripts/proposals/2026-12-12-freshness-gate.md` (shrink threshold for mandatory lists with an MLRO override, audit the delta).

## BLOCKED / not checked
- How the real EOCN/UN parsers behave on truncated or reshaped pages (needs captured fixtures; no live network use); whether any adapter has its own minimum-count check (UN raises on 0 only).
- A real proxy chain; real UAE PASS responses; real Stripe live-mode behaviour.
- The `/system/grant-trial` route over HTTP (standing rule).
- PC1/PC1b, BO1, VE1 and FG1 still open.

## Files / commit
`repro_redteam/probe_shrunken_refresh.py`, `scripts/proposals/2026-12-12-freshness-gate.md` (FG3 added), `reports/daily/2026-12-14/`. Branch `routine/2026-12-14-red-team` (built on the 2026-12-13 branch; no application code touched). Commit SHA: see final reply.

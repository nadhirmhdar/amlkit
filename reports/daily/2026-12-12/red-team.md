# Red team daily, 2026-12-12 (short: master unchanged)

## Instructions I ran under
Daily routine message (DATE 2026-12-12; shortcut applies when master is unchanged: probe one not-checked area, keep short; local only; push to `routine/2026-12-12-red-team`, never master; final reply = this report). Standing rules win: no production, no /system/*, no secrets, additive only, stop after delivery. GitHub state read with `git ls-remote` only. Ran against a throwaway worktree of origin/master (removed afterwards).

## Headline: **AMBER**. Master is unchanged; the freshness gate in front of onboarding passes when only one of the two mandatory sanctions lists is fresh, and an empty list raises no warning.

Master: `f3c8227121fbec1d4c3860c63b4a383a4656f975` (same as 2026-11-24 to 12-11). Newest PR still #468; none opened or merged since.

## What I did
Read where `StaleDatasetsError` is raised (`cases.manager.onboard`) and `ingest.loader.datasets_fresh` / `staleness_report` / `load`. `repro_redteam/probe_freshness_gate.py` (scratch DB, run against origin/master): inserted the two mandatory screenable datasets (`ae_local_terrorists`, `un_consolidated`) and set fresh, stale and empty combinations. Evidence: `evidence/probe_freshness_gate_on_f3c8227.txt`.

## Findings
- **FG1 (CONFIRMED at runtime, medium-low): one fresh list is enough.** `datasets_fresh()` is True when UN is fresh and the UAE local terrorist list is stale (1000 h old), and also when the local list is fresh and UN is stale. The stale-breach report does name the stale list, but onboarding is not refused, so customers are screened against a stale mandatory list. Only "both stale" returns False. The docstring says "at least one", so it is the documented rule, but it undercuts the intent of the error text "no fresh mandatory sanctions dataset".
- **FG2 (CONFIRMED at runtime for the report; PLAUSIBLE for the wipe): an empty mandatory list is not flagged.** With UN fresh and the local list at 0 entities and a recent `last_refresh`, `datasets_fresh()` is True and `staleness_report` lists no breach. By reading, `load()` deletes every stored entity not in the incoming payload and has no shrink or zero guard, so an adapter that parses zero entities after a site layout change would empty the list while the dataset looks recently refreshed. I did not check whether each adapter raises on zero results, so the wipe itself is not confirmed.
- **Other screening entry points (informational):** only `onboard` checks freshness; ad-hoc `/screen`, rescreen and the mobile screen routes do not, though they show the staleness banner/summary. Not exercised.
- Held fixes: `scripts/proposals/2026-12-12-freshness-gate.md` (require all mandatory lists, name the stale one; refuse an empty or sharply smaller refresh and flag zero entities).

## BLOCKED / not checked
- Per-adapter behaviour on empty or changed source pages (needs the live sources or captured fixtures); what the screening pages show for a stale list.
- A real proxy chain; real UAE PASS responses; real Stripe live-mode behaviour.
- The `/system/grant-trial` route over HTTP (standing rule).
- PC1/PC1b, BO1 and VE1 still open (see 2026-11-23, 2026-12-09, 2026-12-10).

## Files / commit
`repro_redteam/probe_freshness_gate.py`, `scripts/proposals/2026-12-12-freshness-gate.md`, `reports/daily/2026-12-12/`. Branch `routine/2026-12-12-red-team` (built on the 2026-12-11 branch; no application code touched). Commit SHA: see final reply.

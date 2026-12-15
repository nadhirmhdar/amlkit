# Red team daily, 2026-12-15 (short: master unchanged)

## Instructions I ran under
Daily routine message (DATE 2026-12-15; shortcut applies when master is unchanged: probe one not-checked area, keep short; local only; push to `routine/2026-12-15-red-team`, never master; final reply = this report). Standing rules win: no production, no /system/*, no secrets, additive only, stop after delivery. GitHub state read with `git ls-remote` only. Ran against a throwaway worktree of origin/master (removed afterwards).

## Headline: **AMBER**. Master is unchanged; ad-hoc screening answers `clear: true` with no caveat when no sanctions list is loaded.

Master: `f3c8227121fbec1d4c3860c63b4a383a4656f975` (same as 2026-11-24 to 12-14). Newest PR still #468; none opened or merged since.

## What I did
Took "what the screening pages show for a stale list" from the 2026-12-12 not-checked list. `repro_redteam/probe_screen_stale_clear.py` (scratch DB; MLRO session from `auth.create_session` used as a bearer token) called `POST /api/v1/screen` for a name that is on a test list, in four states: no datasets at all, list loaded and fresh, list 2000 h stale, list stale and emptied. Evidence: `evidence/probe_screen_stale_clear_on_f3c8227.txt`. I did not exercise the web `/screen` page (CSRF flow) this run.

## Findings
- **SC1 (CONFIRMED at runtime, medium-low): `clear: true` when nothing was screened.** With no datasets loaded, and with a stale list whose entities are gone, the mobile response is `clear=True, hits=0, candidates=0`, and the JSON has no coverage, staleness or `incomplete` field (keys: `candidates, clear, hits, low_confidence, query, threshold, unscreenable`). A client that trusts `clear` reports a clean result on an empty watchlist.
- **Stale but populated list (informational):** screening still works and returns the hit (`clear=False, hits=1`) with no staleness note in the payload; onboarding is the only path that checks freshness (FG1, 2026-12-12). The mobile app has a separate endpoint that returns `staleness_report`, so the data exists but is not attached to the screening answer.
- **Alerts:** the populated cases raised an open alert and a console notification, as expected.
- Held fix: SC1 added to `scripts/proposals/2026-12-12-freshness-gate.md` (coverage in the result, `incomplete` when no mandatory list contributed, same warning on the web page).

## BLOCKED / not checked
- The web `/screen` page and customer rescreen output for the same states (not exercised); whether the mobile app itself checks the staleness endpoint before trusting `clear`.
- A real proxy chain; real UAE PASS responses; real Stripe live-mode behaviour.
- The `/system/grant-trial` route over HTTP (standing rule).
- PC1/PC1b, BO1, VE1, FG1 and FG3 still open.

## Files / commit
`repro_redteam/probe_screen_stale_clear.py`, `scripts/proposals/2026-12-12-freshness-gate.md` (SC1 added), `reports/daily/2026-12-15/`. Branch `routine/2026-12-15-red-team` (built on the 2026-12-14 branch; no application code touched). Commit SHA: see final reply.

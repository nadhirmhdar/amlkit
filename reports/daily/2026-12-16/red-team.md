# Red team daily, 2026-12-16 (short: master unchanged)

## Instructions I ran under
Daily routine message (DATE 2026-12-16; shortcut applies when master is unchanged: probe one not-checked area, keep short; local only; push to `routine/2026-12-16-red-team`, never master; final reply = this report). Standing rules win: no production, no /system/*, no secrets, additive only, stop after delivery. GitHub state read with `git ls-remote` only. Ran against a throwaway worktree of origin/master (removed afterwards).

## Headline: **AMBER**. Master is unchanged; the web screening page also reports "no match / clear" with no coverage warning when no sanctions list is loaded, so SC1 is not mobile-only.

Master: `f3c8227121fbec1d4c3860c63b4a383a4656f975` (same as 2026-11-24 to 12-15). Newest PR still #468; none opened or merged since.

## What I did
Followed up yesterday's "web `/screen` page for the same states". `repro_redteam/probe_web_screen_stale.py` (TestClient, scratch DB, MLRO session cookie plus CSRF token) posted a name that is on a test list to `POST /screen` in four states and searched the rendered page text for warning words. Evidence: `evidence/probe_web_screen_stale_on_f3c8227.txt`.

## Findings
- **SC1 on the web page (CONFIRMED at runtime, medium-low):** with no datasets loaded, and with a stale list whose entities are gone, the page contains "no match" and "clear" and none of: stale, not loaded, refresh, coverage, incomplete, out of date. An operator reading it sees a clean result for a screen that covered nothing.
- **Stale but populated list (CONFIRMED, informational):** the page shows the hit with no staleness wording either. Freshness is only enforced at onboarding (FG1).
- **Limits of this check:** I searched only the screening page text. A global banner or the dashboard may warn elsewhere (the staleness summary exists in `queries.py`); I did not check whether it appears on this page for non-MLRO roles or on other screens.
- Held fix unchanged: SC1 in `scripts/proposals/2026-12-12-freshness-gate.md` (coverage in the result and a warning on the page and in the mobile JSON).

## BLOCKED / not checked
- Customer rescreen and periodic-review screens for the same states; whether the mobile app checks the staleness endpoint before trusting `clear`.
- A real proxy chain; real UAE PASS responses; real Stripe live-mode behaviour.
- The `/system/grant-trial` route over HTTP (standing rule).
- PC1/PC1b, BO1, VE1, FG1, FG3 and SC1 still open.

## Files / commit
`repro_redteam/probe_web_screen_stale.py`, `reports/daily/2026-12-16/`. Branch `routine/2026-12-16-red-team` (built on the 2026-12-15 branch; no application code touched). Commit SHA: see final reply.

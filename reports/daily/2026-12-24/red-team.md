# Red team daily, 2026-12-24 (short: master unchanged)

## Instructions I ran under
Daily routine message (DATE 2026-12-24; shortcut applies when master is unchanged: probe one not-checked area, keep short; local only; push to `routine/2026-12-24-red-team`, never master; final reply = this report). Standing rules win: no production, no /system/*, no secrets, additive only, stop after delivery. GitHub state read with `git ls-remote` only. Ran against a throwaway worktree of origin/master (removed afterwards).

## Headline: **AMBER (carried)**. Master is unchanged; the test files around the areas I probed all pass, so none of the open findings is hidden by a failing suite, and none is covered by a test either.

Master: `f3c8227121fbec1d4c3860c63b4a383a4656f975` (same as 2026-11-24 to 12-23). Newest PR still #468; none opened or merged since.

## What I did
No new probe area is left that I can check locally (see 2026-12-23). As the one check for today I ran the test files for the areas under review on origin/master: matching, PEP dedupe, billing, UAE PASS, grant-trial, Wikidata PEP ingest and country matching. Evidence: `evidence/targeted_tests_on_f3c8227.txt`.

## Findings
- **Targeted suite (CONFIRMED green):** 231 passed, 0 failed, in 69 s.
- **Coverage gap (CONFIRMED by reading the open-findings list):** these green tests do not assert the behaviours behind the open findings (PC1/PC1b, BO1, VE1, FG1, FG3, FG4, FG5, SC1/RS1). `tests/test_pep_dedupe.py` even pins the merge itself. So a fix would need new tests, and my `repro_redteam/` probes (for example `probe_billing_invoice_order.py`, which is written as a pytest test) can serve as starting points.
- No new finding. Open items and held fixes are unchanged (table in `reports/daily/2026-12-23/red-team.md`).

## BLOCKED / not checked
- Live EOCN/UN behaviour on truncated pages; the real purge path; a real proxy chain; real UAE PASS and Stripe live mode; the `/system/grant-trial` route over HTTP (standing rule).

## Files / commit
`reports/daily/2026-12-24/` only. Branch `routine/2026-12-24-red-team` (built on the 2026-12-23 branch; no application code touched). Commit SHA: see final reply.

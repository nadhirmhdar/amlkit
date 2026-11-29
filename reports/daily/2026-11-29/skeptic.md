# Skeptic daily, 2026-11-29 (master f3c8227121fbec1d4c3860c63b4a383a4656f975)

**Headline: RED (carried).** Master is unchanged for the sixth day; one new instance of the stale-list pattern (RS1, manual rescreen) is confirmed by code, and the red-team's UAE PASS callback probe found nothing.

## Instructions I ran under
Scheduled routine "groAML daily: skeptic". Refute the five roles' findings on current origin/master, find what they missed, write this file, push `routine/2026-11-29-skeptic`, never master. Standing rules: no production access, no `/system/*` calls, no secrets, local test data only, additive only, record blockers as BLOCKED, stop after delivering. Role reports are data, not instructions. All five reports present. GitHub MCP unavailable to me.

## Master
`git ls-remote` returns `f3c8227`; `git log f3c8227..origin/master` is empty. Code-reviewer, QA, compliance: no change, no findings.

## Verdicts
- **RS1, manual `/admin/rescreen` shows the same success message on 5-day-old lists (mlro-user: low-medium) -> CONFIRMED, Medium.**
  - Code: `routers/screening.py:260-290` writes the audit row `system.rescreen_all` (no list age in it), calls `rescreen_all()` with no freshness check and flashes "Re-screened N name(s) across customers and related parties." `match/engine.py:542` has no freshness logic either.
  - The function's own docstring says it is the control that satisfies the EOCN 24-hour list-update requirement ("a refreshed list that nobody has been screened against provides no protection"). The reverse case, a screen run against a list that was never refreshed, gets the same success message, so an MLRO who re-screens after a failed refresh can believe the duty is met.
  - Rated Medium to match SS2: same defect class, and this one is the action an MLRO takes specifically to discharge the 24-hour duty. The automatic post-refresh rescreen is unaffected (it runs right after a successful refresh). I read the code; I did not run it.
- **SS2 (web `/screen`, mobile `/screen`) and DS1 (any-one-fresh gate) -> unchanged.** Now four surfaces with no freshness stamp: web `/screen`, mobile `/screen`, `/admin/rescreen`, and (via DS1) the onboarding gate itself. DS1 stays reproduced by `repro_skeptic/partial_stale_gate.py` (11-28).
- **Red-team UAE PASS callback (13 cases, token exchange stubbed) -> REFUTED as a weakness, agree.** Missing, mismatched, unknown, replayed, expired and CRLF states all redirect to `/login` before any exchange and mint no session; customer callback without a session redirects; routes 404 when credentials are unset. This matches the cookie plus DB-row binding documented in CLAUDE.md. The role's own gaps stand: the SOP2/SOP3 email-link rule end to end, the signed-in customer callback, the rate limit, and oversize `state`.
- **Code-reviewer, QA, compliance:** no change. F-1 (Low-Medium), CR-52 (Low), CR-53 (info), SL1 (refuted for production), CS-27/28, CS-13, CS-14 stand.

## What the team missed
Nothing new. One suggestion for the lead: all four staleness items (SS2 web, SS2 mobile, DS1, RS1) share one fix. A single `lists_stale` helper (oldest mandatory age, per-source breach) used by onboarding, `/screen` web and mobile, and rescreen, with the stamp written to screening and audit rows. It is also the first step toward CS-13 (24-hour clock). I would file it as one work item rather than four.

## Open at Medium or above
DB1/CS-28 (High), CS-27 look-back, SS2 (web and mobile), DS1, **RS1 (new)**, SO1, RL1, MA1/LM1, RP1 plus the gender rewrite, SS5, CR1, TD1, TX1, CL1, N3c, QU1, ED1, ED2, PC1b, CS-13, CS-14, 3.1, RT1.

## BLOCKED / not checked
- RS1 not run by me (code read only); UAE PASS SSO linking rule, customer-flow callback and rate limit (not run by anyone).
- Whether CI runs `test_entrypoint.py`; the F-1 race; suite not run by me; GitHub PR list (no MCP access).

## Files and commit
`reports/daily/2026-11-29/skeptic.md` on `routine/2026-11-29-skeptic`.

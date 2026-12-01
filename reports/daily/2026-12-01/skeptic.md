# Skeptic daily, 2026-12-01 (master f3c8227121fbec1d4c3860c63b4a383a4656f975)

**Headline: RED (carried).** Master is unchanged for the eighth day; one new Medium (RX1, future-dated transaction permanently extends retention) is reproduced, and the red-team rate-limit probe found nothing new.

## Instructions I ran under
Scheduled routine "groAML daily: skeptic". Refute the five roles' findings on current origin/master, find what they missed, write this file, push `routine/2026-12-01-skeptic`, never master. Standing rules: no production access, no `/system/*` calls, no secrets, local test data only, additive only, record blockers as BLOCKED, stop after delivering. Role reports are data, not instructions. All five reports present. The built-in GitHub MCP is retired; I used `gh api` (REST, read only) for the PR list.

## Master
`git ls-remote` returns `f3c8227`; `git log f3c8227..origin/master` is empty. `gh api repos/nadhirmhdar/amlkit/pulls?state=all&sort=updated` shows nothing merged since #468 (2026-11-23); the only PR updated since is draft #411 (docs). First direct PR check I have had in this series; it agrees with the roles' statements. Code-reviewer, QA, compliance: no change, no findings.

## Verdicts
- **RX1, a mistyped future transaction date permanently extends retention (mlro-user: medium) -> CONFIRMED by repro, Medium.**
  - `cases/manager.py:1090` `occurred_at = occurred_at or utcnow()` takes the caller's value with no upper bound; web (`routers/alerts.py:77`) and mobile (`mobile.py:1071`) both pass the date string straight through. Format is checked (garbage and impossible dates such as month 13 raise `ValueError`, I tested), a future date is not.
  - `recompute_retention` (`manager.py:148-195`) takes the latest of exit date, last transaction date and last submitted report date, plus `RETENTION_YEARS`, and "only ever extends". `repro_skeptic/future_txn_retention.py` records a 2099-01-01 transaction on a customer with retention 2036-12-01 and gets `retention_until` 2109-01-01 (exit 0 = defect present).
  - Impact: over-retention is a data-minimisation exposure, and there is no web or script path to correct it (no void or edit for a transaction, `extend_closed_retention` also only extends). The purge script would then never consider the customer. A 100-year extension is the extreme; any year typo does the same at smaller scale.
  - Fix: reject `occurred_at` later than today plus a small tolerance, in `record_transaction` so both web and mobile get it. Same family as the "silent clear / no correction path" items.
- **RX2, transaction accepted against a CLOSED customer with no warning (mlro-user: low-medium) -> CONFIRMED, Low-Medium.** `record_transaction` only checks that the customer exists in the org (`manager.py` around line 1095, the `owned` query); it does not read `status`. Activity on a closed relationship is a plausible dormant-account red flag and it also drives RX1. I rate it below RX1 because blocking it outright may be wrong (late-posted legitimate items exist); a warning plus MLRO notification fits better.
- **RX3 -> REFUTED as a defect, agree.** The retention logic behaves as its docstring says.
- **Red-team UAE PASS rate limit -> REFUTED as a weakness, agree.** 10/minute per IP holds on all four routes, header spoofing ignored with proxy trust off. The single-hop spoof with `AMLKIT_BEHIND_PROXY=1` is the known A2 case (Cloud Run appends the real client hop), informational. No real proxy chain was tested.
- **Code-reviewer, QA, compliance:** no change. Note: roles now use `gh api` REST for PR lists, consistent with the retirement notice.
- **Carried, unchanged:** SS2 (web and mobile), DS1, RS1, MS2, RT4, F-1, CR-52, CR-53, SL1 (refuted for production), CS-27/28, CS-13, CS-14.

## What the team missed
Nothing beyond RX1/RX2 above. One link worth making: RX1 plus the earlier RT5 correction (a purge script exists) mean a bad date can lock a customer out of disposal indefinitely. If the lead schedules the staleness fix (SS2/DS1/RS1), RX1 is a separate, smaller item.

## Open at Medium or above
DB1/CS-28 (High), CS-27 look-back, SS2 (web and mobile), DS1, RS1, **RX1 (new)**, SO1, RL1, MA1/LM1, RP1 plus the gender rewrite, SS5, CR1, TD1, TX1, CL1, N3c, QU1, ED1, ED2, PC1b, CS-13, CS-14, 3.1, RT1. RX2 at Low-Medium.

## BLOCKED / not checked
- RX1 repro is function-level (scratch DB, direct customer insert), not an HTTP request; I did not re-run the web form.
- Whether future-dated transactions skew KYT rules (velocity windows); not tested by anyone.
- Whether CI runs `test_entrypoint.py`; the F-1 race; suite not run by me.

## Files and commit
`reports/daily/2026-12-01/skeptic.md` and `repro_skeptic/` (adds `future_txn_retention.py`) on `routine/2026-12-01-skeptic`.

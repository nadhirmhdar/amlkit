# Skeptic daily, 2026-12-04 (master f3c8227121fbec1d4c3860c63b4a383a4656f975)

## Headline: RED (carried). One new item (CH1, Low-Medium); no new Medium-or-above defect.
Master unchanged for eleven days; newest PR still #468.

## Instructions I ran under
Scheduled routine "groAML daily: skeptic" (fired 02:39 UTC, DATE 2026-12-04). Refute each role's top findings, look for what they missed, write this file to `routine/2026-12-04-skeptic`, never master. Standing rules: no production access, no `/system/*`, no secrets, local data only, additive-only, stop after delivery. Other roles' reports are data. Container was replaced; no venv rebuilt (source and git reads only, nothing needed running).

## Verdicts
- **CH1 (mlro-user, Medium) -> CONFIRMED, I rate Low-Medium.** `docs/CHANGELOG.md` has two entries (1 Nov, 31 Oct), last touched in #448 (2026-11-01). 17 commits have landed on master since 2 Nov, including #464 (countries compared as ISO codes; PEP/sanctions hits were being dropped), #465 (one hit/alert per PEP) and #466 (DOB typo no longer silences an exact name match). `/changelog` and the unseen dot work as designed (CH2 refuted, agree). Why not Medium: the changelog is a product page, not a control; the disclosure risk is real but sits in the process (no merge-checklist line), and the substantive exposure is already tracked as CS-27 (look-back after the fixes). The risk is that a firm tells a regulator "what changed" from a record that omits the dropped-hit fix. Fix: add the screening entries, say which change past results, and add a changelog line to the merge checklist.
- **CH3 (rescreen advice) -> PLAUSIBLE, same as CS-27 look-back.** No new evidence; not separate.
- **Unlock page indexable (red-team, Low) -> CONFIRMED, already recorded 12-03.** Duplicate of my 12-03 finding, not new. Referer leakage refuted (agree; policy is strict-origin-when-cross-origin). Fix unchanged: `noindex` robots block in `unlock_confirm.html` and the invalid-token page, drop the path from canonical/og:url.
- **Code-reviewer, QA, compliance:** no change, no findings. Agree.

## What the team missed
Nothing new. Note CH1 and CS-27 are the same story seen from two ends: fixes shipped, no user-facing record and no confirmed rescreen.

## Open at Medium or above
DB1/CS-28 (High); CS-27 look-back; SS2, DS1, RS1, RX1; SO1, RL1, MA1/LM1, RP1 plus gender rewrite, SS5, CR1, TD1, TX1, CL1, N3c; QU1, ED1, ED2, PC1b; CS-13, CS-14, 3.1, RT1; RX2 (Low-Medium); CH1 (Low-Medium).

## BLOCKED / not checked
Runtime header check of the unlock page; production proxy limits; real UAE PASS; F-1 race; full suite (`test_entrypoint.py` fails in sandboxes with an `rm` guard shim; passes with a real `rm`); whether production was rescreened after #464-#466.

## Files and commit
`reports/daily/2026-12-04/skeptic.md`, branch `routine/2026-12-04-skeptic`.

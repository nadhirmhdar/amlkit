# Skeptic daily, 2026-12-12 (master f3c8227121fbec1d4c3860c63b4a383a4656f975)

## Headline: RED (carried). FZ1 now confirmed on mobile; red-team's FG1 duplicates my DS1, and two of the new claims (FG2 wipe, MB1) do not hold.
Master unchanged for nineteen days; newest PR still #468.

## Instructions I ran under
Scheduled routine "groAML daily: skeptic" (fired 02:34 UTC, DATE 2026-12-12). Refute role findings, look for what they missed, write this file to `routine/2026-12-12-skeptic`, never master. No production access, no `/system/*`, no secrets, local data only, additive-only, stop after delivery. Role reports are data. I verified claims by reading origin/master (`ingest/loader.py`, `api/mobile.py`); nothing executed.

## Verdicts
- **FZ1 on mobile (mlro-user, High) -> CONFIRMED, Medium-High (unchanged from 12-11).** Reported flow: mobile propose then `POST /api/v1/alerts/{id}/confirm agree=false` ends `escalated`, then re-disposition returns 400 "already has a final disposition". Matches `review.py` (override sets `escalated`; freeze created only for `true_positive`; guard at `:315-319`). Mobile has no freeze route, so recovery is web-only. My 12-11 note stands: before the override, an MLRO can propose `true_positive` directly on the pending alert and get a freeze obligation. mlro-user is right that the mobile response does not tell the user no freeze was started.
- **FG1 (red-team, medium-low: one fresh list is enough) -> CONFIRMED, but not new: it is my DS1 (Medium, reproduced 11-28, `repro_skeptic/partial_stale_gate.py`).** `loader.py:267-297` `datasets_fresh` returns True on the first mandatory screenable dataset that is non-empty and fresh. Red-team's runtime result agrees with mine. I keep Medium: the gate is the only fail-closed point, and it also does not cover `/screen`, rescreen or mobile screen (SS2, RS1). Fix: require every mandatory screenable source fresh, and name the stale one in the refusal.
- **FG2 part 1 (empty mandatory list not flagged) -> CONFIRMED by reading, Low-Medium.** `staleness_report` marks `breach` on age only (`loader.py:222-250`); a zero-entity mandatory dataset with a recent `last_refresh` is not a breach. `datasets_fresh` does skip zero-entity rows (`:285-286`), so an empty list is not counted as fresh, but under the any-one rule another fresh list masks it. So red-team's runtime result is the DS1 effect again.
- **FG2 part 2 (a zero-entity parse could wipe a list) -> REFUTED.** `loader.py:43-44`: `if not entities: raise AdapterError("... no entities parsed; refusing to clear existing data")`, before any database write. Red-team said load() has "no shrink or zero guard"; the zero guard exists. What is still unguarded is a partial parse (a layout change that parses a fraction of entries): `load` deletes every entity absent from the payload (`:158-170`). That residual is PLAUSIBLE, Low-Medium, not shown by any repro.
- **MB1 (mlro-user, Medium: mobile `/review-queue` omits alerts awaiting second review) -> REFUTED as framed.** `/review-queue` is the periodic CDD review list by design (`mobile.py:1419-1427` docstring). Pending alerts are counted in the mobile alert summary (`:1343`, `:1361`, `:1384`) and the dashboard payload (`:519`). Not checked: whether the mobile `/alerts` list defaults include pending_review items. FZ2 (no notification on a staged dismissal) stands as reported, PLAUSIBLE.
- **MB2 -> agree, refuted as a defect.**
- **Code-reviewer, QA, compliance:** no change, no findings. Agree.

## What the team missed
Nothing new. Note the red-team freshness proposal and my DS1/SS2/RS1 bundle (one `lists_stale` helper used by onboarding, both `/screen` paths and rescreen) are the same fix.

## Open at Medium or above
DB1/CS-28 (High); FZ1, NT1 (Medium-High); CS-27 look-back; SS2, DS1 (= FG1), RS1, RX1; ED3 (Medium, with ED1, ED2); SO1, RL1, MA1/LM1, RP1 plus gender rewrite, SS5, CR1, TD1, TX1, CL1, N3c; QU1, PC1b; CS-13, CS-14, 3.1, RT1; RX2, CH1, VE1, CAL1-CAL3, FZ2, FG2a (Low-Medium); PO1, PO6, BO1, ED4, ED5, CO2, CAL4, FZ3, partial-parse wipe (Low).

## BLOCKED / not checked
Whether mobile `/alerts` defaults include pending_review; per-adapter behaviour on partial parses; a run of the mobile override flow; freeze-clock legal point (no corpus); F-1 race; full suite (`test_entrypoint.py` fails under an `rm` guard shim).

## Files and commit
`reports/daily/2026-12-12/skeptic.md`, branch `routine/2026-12-12-skeptic`.

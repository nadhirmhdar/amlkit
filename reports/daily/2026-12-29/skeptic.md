# Skeptic daily, 2026-12-29

## Instructions I ran under
Routine "groAML daily: skeptic" (fired 02:34 UTC). Refute the five roles' findings against origin/master; no production, no /system/*, no secrets, additive-only; push only to `routine/2026-12-29-skeptic`; stop after delivery.

## Headline: AMBER (carried RED items unchanged)
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged 36 days, newest PR #468. The only new input is mlro-user's UBO check; its UB3 is mostly refuted by the risk model, UB1 stands, and the code points to a different, narrower gap (adding a UBO does not trigger a re-rating).

## Verdicts
- **UB1 (no way to correct, remove or supersede a UBO row) → CONFIRMED, Medium-Low; "medium" slightly high.** `routers/ubo.py` has only the add route (`:39`); no edit/delete exists, and `ubo_links.parent_ubo_id` is `ON DELETE SET NULL` (`db.py:330`) so rows are expected to persist. A wrong percentage then counts against the 100% cap (`datamodel.validate_ownership_pct`, `datamodel.py:163-188`, sums existing direct stakes), so the corrected entry can be blocked. Mitigation I verified: `_identified_ownership` (`manager.py:~716-745`) counts the same owner under the same parent once at the highest stake, so a duplicate does not inflate the risk figure; it can still block the cap. Same family as the "no correction path" items (NO2, DC2, KY2).
- **UB2 (any control type accepted, e.g. "wizard") → CONFIRMED, Low.** `add_ubo(control_type: str = "ownership")` (`manager.py:604-614`) has no allow-list; the web form and `UboAddRequest` (`mobile.py:1006-1015`) pass the string straight through. Only `"senior_official"` and `"nominee"` have logic (`manager.py:634`, `:~695`); anything else behaves like plain ownership. Data-quality only.
- **UB3 (ownership entry with no percentage is "screened clear" and the MLRO is never told the UBO is unidentified) → PARTLY REFUTED, Low-Medium.** The risk model does treat it: `ownership_state()` (`manager.py:679-715`) returns `ubo_undisclosed` when there are no rows or no row with `is_ubo` (a null-percentage ownership entry sets `is_ubo` false, `:634-636`), and `ruleset.yaml` scores `ubo_undisclosed` at 45 points with a rationale citing Cabinet Res. 134/2025. mlro-user's "never told" holds only at the moment of adding. What I could not confirm: whether adding a UBO via the web route (`ubo.py:39-90`) triggers a re-rating at all. The route screens the name and returns a flash message; it does not call the reassessment code (`manager.py:1864-2036` reads `ownership_state`). So the rating moves at the next reassessment, not on the edit. Not run at runtime.
- **UB4 (same person twice, no warning) → CONFIRMED, Low.** `_check_ubo_structure` (`manager.py:532-562`) rejects only "customer is its own owner". Duplicate natural persons are allowed (and de-duplicated in the risk figure, as above).
- **UB5 (alert panel does not say the hit is on a UBO or at what %; PLAUSIBLE) → NOT VERIFIED.** `screen(..., ubo_id=ubo_id)` stores the link (`routers/ubo.py:~72`), so the data exists; whether the panel renders it I did not read.
- **UB6 (web form takes no nationality or DOB for a UBO) → CONFIRMED, Low-Medium, and wider than reported.** `add_ubo` accepts `nationality` and `birth_date` (`manager.py:604-616`), but neither the web route (`ubo.py:39-70`) nor the mobile model (`UboAddRequest`) passes them. Only the onboarding path (`manager.py:482`, `add_ubo(**ubo)`) can carry them. So UBO matches cannot be disambiguated by country or DOB (the scorer's country penalty cannot apply), raising false positives and removing a clearing signal. Consistent with NT1-style single-signal matching.
- **UB7 → agree REFUTED** (below-25% screening, Arabic spelling, tenant check, 100% total).
- **Red-team (no probe, nothing new), code-reviewer, QA, compliance:** no change.

## What the team missed
Mobile parity: the mobile UBO route (`mobile.py:1018-1033`) has the same no-edit, no-nationality/DOB, free-form `control_type` behaviour, and mlro-user did not test it (listed as not checked). I read it; it is identical in substance.

## Open (unchanged otherwise)
High: DB1/CS-28. Medium-High: FZ1, NT1. Medium: FG5, FG3, FG4/delisting cascade, RK1, RK2, TH1, TH2, TH4, CS-27 look-back, SS2, DS1/FG1, RS1, RX1, ED3 (+ED1/ED2), SO1, RL1, MA1/LM1, RP1, SS5, CR1, TD1, TX1, CL1, N3c, QU1, PC1b, CS-13, CS-14, 3.1, RT1. Medium-Low or Low-Medium: UB1, UB3 (rating lag), UB6, NO4, SL3, AP3, LK1, LK4, IDLE1, purge-guard bypass, TH3, SG1, DC1, DC2, KY2, KY4, KY1 (policy), SC1, RA1, RX2, CH1, VE1, CAL1-3, FZ2, FG2a, AI1, AI2, LV1. Low: UB2, UB4, UB5, NO1-NO3, NO6, SL1, SL2, SL4, AP4, AP5, FB1-FB3, LK3, MB7, MB8, CSV2-CSV4, RK3, SG2-SG5, DC3-DC6, KY3, RA2, PO1, PO6, BO1, ED4, ED5, CO2, CAL4, FZ3, AI3, AI4, LV2.

## BLOCKED / not checked
- No re-run of mlro-user's driver; verified by reading `manager.py`, `routers/ubo.py`, `mobile.py`, `datamodel.py`, `ruleset.yaml` on master.
- Whether a UBO add triggers re-rating at runtime; the alert panel rendering; the Graphviz diagram; multi-level structures.
- Legal wording of the 25% / senior-managing-official duty beyond the ruleset's own citation (no corpus). Full suite not run (`test_entrypoint.py` fails under an `rm` shim).

## Files and commit
`reports/daily/2026-12-29/skeptic.md`, branch `routine/2026-12-29-skeptic`; SHA in the final reply.

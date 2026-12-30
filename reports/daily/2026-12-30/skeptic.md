# Skeptic daily, 2026-12-30

## Instructions I ran under
Routine "groAML daily: skeptic" (fired 02:34 UTC). Refute the five roles' findings against origin/master; no production, no /system/*, no secrets, additive-only; push only to `routine/2026-12-30-skeptic`; stop after delivery.

## Headline: AMBER (carried RED items unchanged)
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged 37 days, newest PR #468. The only new input is mlro-user's mobile UBO check: four Low findings that are real in the code, and one (UM1, a 500 on `NaN`) whose cause is plausible but that I could not reproduce here.

## Verdicts
- **UM1 (`"ownership_pct": NaN` in a JSON body gives a bare 500) → PLAUSIBLE, Low; not reproduced.**
  - Mechanism consistent with the code: `UboAddRequest` (`mobile.py:1006-1015`) is a Pydantic model whose `field_validator` calls `validate_ownership_pct` (`datamodel.py:163-188`), which rejects non-finite values with `ValueError`. Pydantic turns that into a validation error, and FastAPI's default handler then tries to serialise the error including the offending input (`NaN`) to JSON, which strict JSON encoding refuses. `amlkit/api/app.py` registers no `RequestValidationError` handler (only `RateLimitExceeded`, `app.py:145`), so the default applies.
  - I tried to confirm with a minimal FastAPI app using the repo's validator, but this sandbox has no `fastapi` installed and no project venv, so the probe did not run. mlro-user's driver output is the only runtime evidence. Treat as plausible until re-run in a real environment.
  - Impact: authenticated callers only, 500 not a crash of the service, no data written. mlro-user's wider claim ("any field validated the same way is likely affected") is reasonable: the fix would be one handler for `RequestValidationError` that strips `input`, or `allow_inf_nan=False` on the float fields. I did not enumerate those fields.
- **UM2 (no length limit on a UBO name) → CONFIRMED, Low.** `add_ubo` calls only `validate_required_name` (`manager.py:627-628`); no maximum anywhere in `UboAddRequest`. Same class as NO1 (case-note size), and both web and mobile paths share it.
- **UM3 (invalid control type accepted) → CONFIRMED, Low** (same as UB2; `control_type: str`, no allow-list).
- **UM4 (UBO on a natural-person customer accepted and stored) → CONFIRMED, Low.** `add_ubo` checks only that the customer exists in the org (`manager.py:637-642`) and `ownership_state` returns `fully_transparent` for natural persons (`manager.py:~690`), so the rows never affect risk. Harmless data clutter; it does still get screened, which may be useful.
- **UM5 → agree REFUTED.** Total cap, self-ownership (`_check_ubo_structure`), the 200-row cap and all-or-nothing onboarding behave as described.
- **Red-team (no probe, nothing new), code-reviewer, QA, compliance:** no change.

## What the team missed
Nothing material. The recurring pattern across the last four days is the same one-line gap: free-text and enum-like fields (note body, UBO name, control type, feedback text) have no length cap or allow-list at the shared write function. A single shared validation helper for "bounded text" and "known control types" would close NO1, UB2, UM2 and UM3 together; I have not looked for further instances.

## Open (unchanged otherwise)
High: DB1/CS-28. Medium-High: FZ1, NT1. Medium: FG5, FG3, FG4/delisting cascade, RK1, RK2, TH1, TH2, TH4, CS-27 look-back, SS2, DS1/FG1, RS1, RX1, ED3 (+ED1/ED2), SO1, RL1, MA1/LM1, RP1, SS5, CR1, TD1, TX1, CL1, N3c, QU1, PC1b, CS-13, CS-14, 3.1, RT1. Medium-Low or Low-Medium: UB1, UB3 (rating lag), UB6, NO4, SL3, AP3, LK1, LK4, IDLE1, purge-guard bypass, TH3, SG1, DC1, DC2, KY2, KY4, KY1 (policy), SC1, RA1, RX2, CH1, VE1, CAL1-3, FZ2, FG2a, AI1, AI2, LV1. Low: UM1 (plausible), UM2-UM4, UB2, UB4, UB5, NO1-NO3, NO6, SL1, SL2, SL4, AP4, AP5, FB1-FB3, LK3, MB7, MB8, CSV2-CSV4, RK3, SG2-SG5, DC3-DC6, KY3, RA2, PO1, PO6, BO1, ED4, ED5, CO2, CAL4, FZ3, AI3, AI4, LV2.

## BLOCKED / not checked
- UM1 not reproduced: no `fastapi` or project venv in this sandbox; verified by reading `mobile.py`, `datamodel.py` and `app.py` only.
- Other mobile float fields with the same pattern (risk, transactions); cross-firm mobile UBO add (stopped by the MFA lock in mlro-user's run).
- Full suite not run (`test_entrypoint.py` fails under an `rm` shim; no venv here).

## Files and commit
`reports/daily/2026-12-30/skeptic.md`, branch `routine/2026-12-30-skeptic`; SHA in the final reply.

# HELD: risk downgrade governance (RK1, RK2) — lead 2026-12-21

Status: HELD for Nadhir. Touches route logic (`amlkit/api/mobile.py`) and `cases/manager.py`, so the lead may not apply it.
Repro: `repro_lead/rk1_rk2_officer_risk_downgrade_2026_12_21.py` (exit 0 on `f3c8227`).

## Defect
- **RK1.** `PATCH /api/v1/customers/{id}/risk-factors` (`api/mobile.py:882-980`) has no role gate. Any operator, an officer included, can lower a rating (high to low) on their own. The only control is a reason of 10 characters, checked by length (`mobile.py:929-930`); `aaaaaaaaaa` passes. The change is audited (`customer.risk_factors_changed`, `downgrade: true`), but nobody approves it.
- **RK2.** The same route accepts `jurisdiction_tier`, and `reassess_risk` uses it before the prior value (`manager.py:2034`). Onboarding derives the tier from nationality (`jurisdiction_tier_for_nationalities`, `manager.py:499`, elevate-only). Reassessment does not re-derive it, so a caller can replace `fatf_blacklist` on an IR national with `standard`. Repro: score 85 → 25, rating high → medium, `requires_edd` True → False (non-PEP). For a PEP, EDD is still required through the `pep` trigger.
- `next_review` is carried forward by the factor edit (repro shows this, which confirms the skeptic). The 36-month interval mlro-user saw comes from the **next** periodic review, which takes the new low rating. So the downgrade does lengthen the review cycle, one review later.

## Proposed change (minimal, two parts)
1. **The nationality-derived tier is a floor at reassessment.** In `reassess_risk` (manager.py, near 2034):
   ```diff
   -        jurisdiction_tier=jurisdiction_tier or _prior_value(factors, "jurisdiction", "standard"),
   +        jurisdiction_tier=jurisdiction_tier_for_nationalities(
   +            conn, _customer_nationalities(conn, customer_id, org_id),
   +            baseline=jurisdiction_tier or _prior_value(factors, "jurisdiction", "standard")),
   ```
   (`_customer_nationalities` reads `customers.nationalities` / `nationality`. The same helper the onboarding path at :499 uses can be reused.) The tier can still be raised, but it can only drop below the FATF-derived level after the nationality itself changes.
2. **A downgrade from high is MLRO-only.** In the mobile route, after the dry-run projection:
   ```diff
            if (projected is not None
                    and _RATING_RANK.get(projected.rating, 0) < _RATING_RANK.get(prior["rating"], 0)
                    and len(reason) < MIN_DOWNGRADE_REASON):
                raise HTTPException(...)
   +        if (projected is not None and prior["rating"] == "high"
   +                and projected.rating != "high" and session.operator_role != "mlro"):
   +            raise HTTPException(status_code=403,
   +                detail="Lowering a high-risk rating needs an MLRO.")
   ```
   Option B (more work): a pending downgrade that a second MLRO approves, in the four-eyes style of `cases/review.py`. The skeptic suggested one shared "control-weakening needs an MLRO" guard for TH1 (threshold up), RK2 (tier override), RK1 (downgrade from high) and TH3/RA1. Option B is the natural home for that guard.

## Tests to add
- An officer PATCH that lowers high to medium or low → 403; an MLRO doing the same with a reason → 200, audited.
- An IR national with `jurisdiction_tier=standard` → the tier stays `fatf_blacklist`, and so does the score.
- A greylist → blacklist raise still works for an officer.
- Regression: the existing downgrade-reason tests in `tests/` still pass.

## Policy question for Nadhir
Is reason-plus-audit an accepted design for officers (as the skeptic reads it), or should a downgrade from high need an MLRO? The lead recommends part 1 in any case (it is a data-integrity fix, not policy) and part 2 at least for high → lower.

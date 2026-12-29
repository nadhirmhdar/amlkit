# Proposal (HELD): beneficial-owner entry gaps UB1-UB4, UB6, UB3' (2026-12-29)

Status: **HELD for human review**. It changes `cases/manager.py`, `api/routers/ubo.py`,
`api/mobile.py` and a template, which the routine may not edit.
Repro: `repro_lead/ub_ubo_entry_2026_12_29.py` (exit 0 on master `f3c8227`).

## Findings (verified on master f3c8227)

| id | lead severity | evidence |
|---|---|---|
| UB3' adding a UBO never re-rates the customer | **MEDIUM** | `routers/ubo.py:66-81` and `mobile.py:1018-1033` call `add_ubo` + `screen` only. Repro: a legal customer onboarded at `low` (score 10) with a 100% owner; a `nominee` row added afterwards moves `ownership_state()` to `nominee_or_bearer` (+40 in `ruleset.yaml:111`), but `risk_assessments` stays at 1 row, `low`/10, until some later reassessment. |
| UB1 no correct/remove/supersede path for a UBO row | MEDIUM-LOW | only POST `/customers/{id}/ubo` exists (web and mobile); no `UPDATE`/`DELETE FROM ubo_links` in either router. A mistyped percentage counts against the 100% cap (`routers/ubo.py:57-62`). |
| UB6 web and mobile cannot record UBO nationality / DOB | LOW-MEDIUM | `add_ubo` accepts them (`manager.py:611-612`); the web form fields and `UboAddRequest` (`mobile.py:1006-1009`) do not, and `screen()` is called with the name only (`routers/ubo.py:71`). |
| UB2 `control_type` free text ("wizard" stored) | LOW | `manager.py:614`, no allow-list. |
| UB4 same person added twice | LOW | `_check_ubo_structure` (`manager.py:532`) rejects only self-ownership. Risk figure de-duplicates (`_identified_ownership`), the 100% cap does not. |

## Proposed diff (sketch)

1. **Re-rate on UBO change (UB3').** After a successful `add_ubo` in both routes, call the
   existing factor reassessment with the prior review date carried forward, as the other
   non-periodic reassessments already do (CLAUDE.md "Periodic review clock"):
   ```python
   # routers/ubo.py, after screen(...)
   from ...cases.manager import reassess_risk
   reassess_risk(db, customer_id, session.org_id, actor=session.operator_name)
   # signature manager.py:1939; reset_review_clock defaults to False, so the
   # periodic-review date is carried forward.
   ```
   Same in `mobile.py:api_customer_add_ubo`. Flash the new rating when it changes.
2. **Allow-list `control_type` (UB2)** in `add_ubo`:
   `if control_type not in {"ownership", "senior_official", "nominee"}: raise ValueError(...)`
   (the three values the `customer.html` select offers).
3. **Nationality and DOB (UB6):** add optional `nationality` / `birth_date` form fields and
   `UboAddRequest` fields, validate with `datamodel.validate_country_code` / `validate_birth_date`,
   pass them to `add_ubo` and to `screen(country=..., birth_date=...)`.
4. **Duplicate warning (UB4):** in the route, if a row with the same `canonical_key` and
   `parent_ubo_id` exists, still add but flash "already recorded; check for a duplicate".
5. **Correction path (UB1):** add `POST /customers/{id}/ubo/{ubo_id}/supersede` that writes a new
   row and sets `superseded_at`/`superseded_by` on the old one (additive columns), excluded from
   `ownership_state` and the 100% sum; audit `ubo.supersede`. No hard delete, so the history stays.
   Needs a schema migration, hence a decision.

Tests to add first (from the repro): re-rating after a nominee add; `control_type="wizard"` -> 422 /
flash; UBO add with nationality reaches `screen`.

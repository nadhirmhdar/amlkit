# HELD: ED3/ED4/ED5, no way to correct a customer's identity details (lead, 2026-12-08)

Status: **HELD for Nadhir**. This adds a write path to customer identity data, and the role rules do not allow route or business-logic edits. It is also a product decision: who may correct, and whether to rescreen.

## Evidence (master f3c8227)
`repro_lead/ed3_ed5_no_identity_correction_2026_12_08.py` exits 0. It found 18 customer write routes (web + mobile). None of them is an edit, update or correct route. `cases.manager` has no `*_customer` edit function. The only writes to identity columns are:
- the UAE PASS backfill, which fills empty fields only (`cases/manager.py:1480-1511`), and
- mobile `PATCH /customers/{id}/risk-factors`, which changes sector, channel and cash level, not identity (`api/mobile.py:935-955`).
`EXIT_REASONS` (`cases/manager.py:100-107`) has no "recorded in error" code (ED4). The same name and DOB can be onboarded under a second reference with no signal, which leaves two active records (ED5).

## Proposed change (outline, not applied)
1. `cases.manager.correct_customer_details(conn, *, org_id, customer_id, changes: dict, reason: str, actor)`:
   - whitelist: `full_name, name_arabic, birth_date, nationality, nationalities, id_number, id_type, gender, address_*`
   - require MLRO role (route-side) and `len(reason.strip()) >= MIN_DOWNGRADE_REASON`
   - `UPDATE customers SET ... WHERE id=? AND org_id=?`, then `audit(conn, actor, "customer.details_corrected", "customer", customer_id, {"old": {...}, "new": {...}, "reason": reason}, org_id=org_id)`
   - then rescreen this customer (`match.engine` single-customer path used by onboarding). If the lists are stale, refuse, the same way `onboard` does (StaleDatasetsError), so a correction never leaves a customer unscreened (see F2/L-177).
   - risk re-assessment with `risk.model.save(carry_next_review=True)`, so the periodic-review clock is untouched (CLAUDE.md convention)
2. Web `POST /customers/{id}/correct-details` (CSRF, MLRO only) plus mobile `PATCH /api/v1/customers/{id}/details` (422 on ValueError).
3. ED4: add `"recorded_in_error": "Recorded in error / duplicate record"` to `EXIT_REASONS`. Open question for Nadhir: should this exit reason keep the record for the 10-year retention? The safe default is yes, so retention is unchanged.
4. ED5: in `onboard`, a non-blocking warning (returned on `OnboardingResult`, flashed on web) when an active customer in the same org has the same normalised name and the same `birth_date`.

## Tests to add with the change
- correction writes one audit row with old and new values, and triggers a rescreen; a corrected name that matches a listed entity raises an alert
- non-MLRO gets 403; cross-org `customer_id` gets 404; a missing reason gets 422
- correction while lists are stale is refused
- `next_review` is unchanged after a correction
- duplicate warning shown for same name + DOB, not shown for a different DOB

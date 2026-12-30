# UM1–UM4: mobile UBO input validation (HELD for human review)

Raised 2026-12-30 by mlro-user (driver `ubo30`); checked by skeptic (source only);
reproduced at runtime by the lead: `repro_lead/um_mobile_ubo_validation_2026_12_30.py`
(exit 0 on master `f3c8227`).

## Findings
| id | Lead severity | What | Where |
|---|---|---|---|
| UM1 | LOW | `"ownership_pct": NaN` (raw JSON) → **500**. `validate_ownership_pct` rejects it, Pydantic raises `RequestValidationError` with `input=nan`, and FastAPI's default handler builds a `JSONResponse`; Starlette renders with `allow_nan=False` → `ValueError: Out of range float values are not JSON compliant: nan` (traceback captured by the lead). | `mobile.py:1006-1015` (also `OnboardUbo`-style model at `mobile.py:589-595`), `app.py:145` (no `RequestValidationError` handler) |
| UM2 | LOW | No length cap on UBO `person_name` (10,000 chars → 200). | `manager.py:627-628` (only `validate_required_name`) |
| UM3 | LOW (= UB2) | `control_type` free text on mobile. | `UboAddRequest.control_type: str` |
| UM4 | LOW | UBO rows accepted on a natural-person customer; `ownership_state` treats natural persons as fully transparent, so they never affect risk (they are still screened). | `manager.py:637-642` |

Not affected: mobile transactions (`record_transaction` rejects non-finite amounts with `math.isfinite`, probe → 400); `/admin/threshold` (range check also rejects NaN, `mobile.py:1572`).

## Proposed diff (needs review: touches `app.py` wiring and `cases/manager.py`)

```python
# amlkit/api/app.py  (next to the RateLimitExceeded handler)
from fastapi.exceptions import RequestValidationError
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from fastapi.exception_handlers import request_validation_exception_handler

async def _validation_handler(request, exc: RequestValidationError):
    # Strip the echoed input: it can be NaN/inf (not JSON-encodable -> 500)
    # and can be large or sensitive (passwords, names).
    errors = [{k: v for k, v in e.items() if k not in ("input", "ctx")} for e in exc.errors()]
    return JSONResponse(status_code=422, content=jsonable_encoder({"detail": errors}))

app.add_exception_handler(RequestValidationError, _validation_handler)
```

```python
# amlkit/cases/manager.py  add_ubo, after validate_required_name
MAX_PERSON_NAME_LEN = 300  # proposal; align with customers.full_name if a cap exists
if len(person_name) > MAX_PERSON_NAME_LEN:
    raise ValueError(f"person_name is longer than {MAX_PERSON_NAME_LEN} characters")
CONTROL_TYPES = {"ownership", "senior_official", "nominee"}  # the values the web form offers (UB2)
if control_type not in CONTROL_TYPES:
    raise ValueError("control_type must be one of: " + ", ".join(sorted(CONTROL_TYPES)))
# UM4 (decision needed): refuse, or warn, when the customer is customer_type='natural'.
```

Tests to add first (red before the fix): the four cases in the repro, as `tests/test_mobile_api.py` cases expecting 422.

Skeptic's wider suggestion, endorsed: one shared "bounded text / known enum" helper used by
`add_case_note` (NO1), `add_ubo` (UM2, UB2/UM3) and feedback (FB1-FB3) instead of per-route fixes.

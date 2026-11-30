# HELD: add exit_date and retention_until to the customer CSV exports (RT4)

Status: HELD for human review (touches a query and two routes; the lead routine is additive-only).
Raised by: mlro-user 2026-11-30 (RT4), confirmed by skeptic and lead. Severity: LOW.
Repro: `repro_lead/rt4_csv_no_retention_2026_11_30.py` (exit 0 = defect present).

## Problem
`/customers.csv` (`amlkit/api/routers/customers.py:664-666`) and mobile `/api/v1/customers.csv`
(`amlkit/api/mobile.py:1512-1513`) carry no `exit_date` or `retention_until`. An MLRO
cannot list the customers that `scripts/purge_expired_customers.py` will soon find eligible
without opening each case file. `_CUSTOMER_SELECT` (`amlkit/queries.py:622`) does not select
either column, so the route alone cannot add them.

## Proposed diff
```diff
--- a/amlkit/queries.py
@@ _CUSTOMER_SELECT
-       c.nationality, c.sector, c.status, c.onboarded_at,
+       c.nationality, c.sector, c.status, c.onboarded_at,
+       c.exit_date, c.retention_until,
--- a/amlkit/api/routers/customers.py  (and the same change in amlkit/api/mobile.py api_customers_csv)
-        ["reference", "full_name", "customer_type", "sector", "status", "rating",
-         "risk_score", "open_alerts", "last_screened", "review_overdue"],
+        ["reference", "full_name", "customer_type", "sector", "status", "rating",
+         "risk_score", "open_alerts", "last_screened", "review_overdue",
+         "exit_date", "retention_until"],
@@
-             c["open_alerts"], c.get("last_screened") or "", c["review_overdue"]]
+             c["open_alerts"], c.get("last_screened") or "", c["review_overdue"],
+             c.get("exit_date") or "", c.get("retention_until") or ""]
```
Columns are appended at the end so existing spreadsheet imports keep their positions.

## Tests to add with it
- `tests/test_api.py`: the header ends with `exit_date,retention_until`; a closed customer's row
  carries its closure date and a retention date of at least closure + `RETENTION_YEARS`.
- The same for mobile `/api/v1/customers.csv`.
- Check that other `_CUSTOMER_SELECT` callers (customer list page, JSON APIs) do not break when
  they see two extra keys. They are dict rows, so they should not.

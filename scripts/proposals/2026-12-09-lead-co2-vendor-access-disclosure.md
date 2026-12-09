# CO2: vendor (super-admin) access to firm data is not disclosed (HELD, needs Nadhir)

Raised by mlro-user 2026-12-09; skeptic PLAUSIBLE Low; lead CONFIRMED Low on master `f3c8227`
(`repro_lead/co2_console_privacy_disclosure_2026_12_09.py`, exit 0).

## Facts (master f3c8227)
- `amlkit/api/routers/console.py:54-92` and `:94-121`: a super-admin can open any org's alerts and
  customers; each drill-down writes `console.org_alerts.view` / `console.org_customers.view`
  into the viewed org's audit trail (`org_id=org_id`). Good.
- `console.py:34-51` `/console` overview writes no audit row. It shows per-org counts only
  (`queries.console_overview`, `queries.py:~1242-1261`), no customer names, so this is INFO.
- `amlkit/web/templates/privacy.html` (134 lines) never mentions that Grovisor staff with
  super-admin rights can open a firm's alerts and customers, nor that such access is logged.

## Why it matters
Firms hold sanctions alerts and STR-adjacent data; tipping-off and confidentiality duties sit with the
firm. A firm's MLRO should know, from the contract and the privacy notice, who at the vendor can see that
data, for what purpose (support), and that every view appears in their audit trail.

## Proposed change (copy only; no route logic)
Add a section to `privacy.html` after "What we don't do":

```html
<div class="section-label">Support access</div>
<p>A small number of Grovisor staff hold a platform administrator role. They can open a firm's
alerts and customer list only to provide support. Every such access is recorded in that firm's
own audit trail, with the staff member's email, and appears in the audit export.</p>
```

Optional (INFO): audit `/console` overview views as `console.overview.view` with `org_id=None`.

Test: a template test asserting the "Support access" section renders on `/privacy`.

Decision for Nadhir: confirm the wording matches the customer contract / DPA before landing.

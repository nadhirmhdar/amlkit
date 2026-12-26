# AP3/AP4: /apply says "we have your details" even when nobody was told (HELD)

Status: HELD for human review (changes route logic in `amlkit/api/routers/public.py`
and a template). Raised by mlro-user (AP3 CONFIRMED low, AP4 PLAUSIBLE) and the
skeptic (AP3 Low-Medium, AP4 Low). Lead verdict: CONFIRMED at runtime, LOW.

## Evidence (master f3c8227)
- `public.py:121-137`: `outcome = mail.send_application_notice(...)` is stored with
  `apps.record_delivery`, then every path returns `RedirectResponse("/apply/thanks")`.
  The honeypot path (`public.py:~117`) returns the same redirect.
- `apply_thanks.html`: "The Grovisor team has your details and will contact you".
- `mail.py:557-562`: with SMTP unset, only a stdout `print` (no logger call).
  `mail.py:574-579`: a failed send IS logged at ERROR (`logger.exception`), so a
  Cloud Logging alert on that is possible today; the not_configured case is silent.
- `repro_lead/ap3_ap4_apply_delivery_2026_12_26.py` exits 0: all three cases
  redirect to `/apply/thanks`; rows stored `not_configured`, `failed`.

## Why LOW
Pre-sales lead capture, not a compliance control. The row is kept and visible in
`/admin/applications` (super-admin). The risk is a lost sales lead plus a page
sentence that is untrue for the not_configured/failed cases. Honeypot parity is
intentional (do not tell bots) and should stay.

## Proposed diff (not applied)
```diff
--- a/amlkit/mail.py
+++ b/amlkit/mail.py
@@ if not is_configured():
-        print(f"\namlkit: no SMTP configured ...")
+        logger.error("quotation request #%s saved but not emailed: SMTP not configured",
+                     application_id)
         return NOT_CONFIGURED
--- a/amlkit/web/templates/apply_thanks.html
+++ b/amlkit/web/templates/apply_thanks.html
-      Thank you. The Grovisor team has your details and will contact you about a quotation
-      using the email address you gave.
+      Thank you. Your request has been recorded. The Grovisor team will contact you about a
+      quotation using the email address you gave. If you have not heard from us within two
+      working days, write to info@grovisor.ae.
```
Wording is neutral across sent/failed/honeypot, so it keeps the honeypot
indistinguishable. Optional (b): show a short reference (application id) via a
signed query param; skipped here because the honeypot would need a fake one.

Test to add with the fix: run the repro as a pytest asserting the new wording and
an ERROR log record for the not_configured case (`caplog`).

## Operator check (Nadhir, no code)
Confirm `AMLKIT_SMTP_HOST` and `AMLKIT_QUOTE_TO` are set on the Cloud Run service,
and look in `/admin/applications` for any rows with `email: not_configured|failed`.

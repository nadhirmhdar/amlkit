# FB1–FB3: PII redaction in the feedback CSV and the logs (lead, 2026-12-25). HELD

Status: **HELD for human review**. The fix changes `amlkit/pii.py`, an existing module that runs on every log record and on all CSV exports. Under the additive-only rule the lead may not edit it.

## Defect (CONFIRMED on f3c8227)
`amlkit/pii.py:24-28`:
```python
_PASSPORT = re.compile(
    r"(?i)(?:passport\s*(?:number|no\.?|#)?[\s:]*)"
    r"([A-Z0-9]{6,9})\b",
    re.IGNORECASE,
)
```
`(?i)` and `re.IGNORECASE` make the capture group match any 6–9 letter word. The optional label group can match nothing, so the regex engine backtracks:
- `passport number is X1234567` -> `passport [REDACTED-PASSPORT] is X1234567`: the number leaks (FB2).
- `passport expired yesterday` -> `passport [REDACTED-PASSPORT] yesterday`: a false positive. This happens in every JSON log line (`logging_config.py:46`) as well as in the exports.
Repro: `repro_lead/fb2_passport_redaction_2026_12_25.py` (exits 0 while the defect is present).

## Proposed diff (not applied)
```diff
-_PASSPORT = re.compile(
-    r"(?i)(?:passport\s*(?:number|no\.?|#)?[\s:]*)"
-    r"([A-Z0-9]{6,9})\b",
-    re.IGNORECASE,
-)
+# Label is case-insensitive; the captured value must contain a digit
+# (real passport numbers do), so ordinary words after "passport" are left alone.
+_PASSPORT = re.compile(
+    r"(?i:passport)(?:\s+(?i:number|no\.?|#))?(?:\s+(?i:is))?[\s:'\"]*"
+    r"((?=[A-Z0-9]*\d)[A-Z0-9]{6,9})\b",
+    re.IGNORECASE,
+)
```
Also replace `m.group(0).replace(m.group(1), ...)` (line 81) with a span-based substitution, so that a value which also occurs inside the label is not replaced in the wrong place.

Tests to add first (they fail on master today): the number is masked in `passport number is X1234567` and in `passport 'X1234567'`; `passport expired` and `passport renewal` are left as they are; the existing pii tests keep passing.

## FB1 / FB3: scope and wording, not code
- IBANs and phone numbers are outside `pii.redact`'s documented scope (module docstring). Options: (a) add IBAN (`AE\d{21}`) and UAE mobile (`(?:\+971|00971|0)5\d{8}`) patterns; (b) leave the scope as it is and state on `/admin/feedback` and in the widget: "Do not enter customer identifiers. The export masks Emirates IDs, labelled passport numbers and emails only."
- Lead recommendation: do (b) now as a template-only change, and (a) together with the regex fix. Adding patterns affects every log line, so it needs its own tests.

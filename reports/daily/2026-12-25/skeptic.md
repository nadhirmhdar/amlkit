# Skeptic daily, 2026-12-25

## Instructions I ran under
Routine "groAML daily: skeptic" (fired 02:34 UTC). Refute the five roles' findings against origin/master; no production, no /system/*, no secrets, additive-only; push only to `routine/2026-12-25-skeptic`; stop after delivery.

## Headline: AMBER (carried RED items unchanged)
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged 32 days, newest PR #468. Only new input is mlro-user's feedback-widget check (clean, with three Low redaction notes that I confirm and explain from the code). Red-team added no probe.

## Verdicts
- **FB1 (CSV masking is label-based and best-effort) → CONFIRMED, Low; documented scope.** `pii.redact` (`amlkit/pii.py:55-85`) is the one function used by the feedback export (`routers/feedback.py:132-144`), the audit export (`routers/audit.py:76-92`), the mobile audit CSV (`mobile.py:1904-1916`), `helpers.py:337`, all log records (`logging_config.py:39`) and the media pipeline. Its module docstring states exactly three patterns: Luhn-validated Emirates ID, passport numbers "ONLY when preceded by 'passport' label", and email. IBANs, phone numbers and free-form passport mentions are not claimed. So mlro-user's "not masked" cases are outside the stated scope, not regressions. The Luhn requirement is also why their first made-up Emirates ID was not redacted (intended: cuts false positives).
- **FB2 (`passport number is X1234567` masks "number" and leaves the number) → CONFIRMED, Low; I found the cause.** `_PASSPORT` (`pii.py:~25-29`) is `passport\s*(?:number|no\.?|#)?[\s:]*([A-Z0-9]{6,9})\b` with `re.IGNORECASE`, so the optional label group can match nothing and the capture group then takes the 6-letter word "number". Consequence both ways: real passport numbers separated from the label by a word, a quote or punctuation survive (their finding), and ordinary 6-9 letter words after "passport" ("passport expired", "passport renewal") are masked as `[REDACTED-PASSPORT]`. Fix: drop IGNORECASE on the capture group or require at least one digit in it.
- **FB3 (no "do not enter customer data" warning; text shown unmasked to the MLRO) → CONFIRMED, Low.** Same firm, so it is an authorised view; the issue is only that the CSV and any vendor handling are not visible. Not checked: whether feedback leaves the firm (they could not see forwarding either).
- **FB4 → agree REFUTED** (escaping, formula defence via `_escape_csv_formula`, size cap, role gate, tenant scope).
- **Red-team (no new probe; suggests pausing or weekly cadence) → NOTED, process only.** Their statement that all ten findings are unchanged agrees with my list. Their suggestion is a decision for Nadhir/dreamon, not mine; for the record my daily run is also near-duplicate now and the only value it added in the last two weeks came from reading code (FG4 cascade children, IDLE1, purge guard, `pii` regex). A weekly cadence plus run-on-change would lose little.
- **Code-reviewer, QA, compliance:** no change, no findings.

## What the team missed
`pii.redact` is also applied to every log record. Its passport pattern masks any 6-9 letter word after "passport", which can corrupt log lines in a screening context where "passport" appears often (OCR, document upload logs). Cosmetic, but it also means a missed redaction cannot be told from a false one when reading logs. Not checked at runtime.

## Open (unchanged otherwise)
High: DB1/CS-28. Medium-High: FZ1, NT1. Medium: FG5, FG3, FG4/delisting cascade, RK1, RK2, TH1, TH2, TH4, CS-27 look-back, SS2, DS1/FG1, RS1, RX1, ED3 (+ED1/ED2), SO1, RL1, MA1/LM1, RP1, SS5, CR1, TD1, TX1, CL1, N3c, QU1, PC1b, CS-13, CS-14, 3.1, RT1. Medium-Low or Low-Medium: LK1, LK4, IDLE1, purge-guard bypass, TH3, SG1, DC1, DC2, KY2, KY4, KY1 (policy), SC1, RA1, RX2, CH1, VE1, CAL1-3, FZ2, FG2a, AI1, AI2, LV1. Low: FB1-FB3, LK3, MB7, MB8, CSV2-CSV4, RK3, SG2-SG5, DC3-DC6, KY3, RA2, PO1, PO6, BO1, ED4, ED5, CO2, CAL4, FZ3, AI3, AI4, LV2.

## BLOCKED / not checked
- No re-run of mlro-user's driver; verified by reading `pii.py` and the call sites on master.
- Runtime check of the passport regex (read only; the backtracking behaviour is clear from the pattern but untested); whether feedback leaves the firm; the widget in a browser.
- Legal view of PII handling duties (no corpus). Full suite not run (`test_entrypoint.py` fails under an `rm` shim).

## Files and commit
`reports/daily/2026-12-25/skeptic.md`, branch `routine/2026-12-25-skeptic`; SHA in the final reply.

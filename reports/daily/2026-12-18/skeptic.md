# Skeptic daily, 2026-12-18

## Instructions I ran under
Routine "groAML daily: skeptic" (fired 02:34 UTC). Refute the five roles' findings against origin/master; no production, no /system/*, no secrets, additive-only; push only to `routine/2026-12-18-skeptic`; stop after delivery.

## Headline: AMBER (carried RED items unchanged)
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged 25 days, newest PR #468. Red-team's FG4 schema map matches what I read on 12-17 (no change in rating); mlro-user's signature findings are overstated: SG1/SG2 are documented design with a mitigation they missed.

## Verdicts
- **FG4 scope (red-team) → CONFIRMED, Medium; agree, and independent of my 12-17 read.** Same facts: `alerts.entity_id` CASCADE (`db.py:366`), `alert_reviews.alert_id` CASCADE (`:428`), `freeze_obligations.alert_id` and `reports.alert_id` SET NULL (`:740, :759`). Only `audit_log` has triggers (`db.py:873, 879`), so nothing guards or logs the deletion. Still no runtime test with review rows and a freeze attached (neither of us ran it).
- **SG1 (signer name/role not checked against the customer) → CONFIRMED as behaviour, Low-Medium; their "medium" is inflated.** `record_signature` (`manager.py:~1190-1245`) requires non-blank purpose/statement/signer_name only, and records `signed_by=actor` (the operator), so the record honestly says who typed it. Its docstring states it is "a basic audit-trail acknowledgment, not a legally-binding UAE e-signature" and says so on purpose. Gap: no "on behalf of / evidence attached" field. Policy question, not a defect.
- **SG2 (hash never verified; no append-only trigger on signatures/case_notes) → PARTLY REFUTED, Low.**
  - Hash scope is deliberate: it covers purpose, statement, signer_name "exactly as shown" so a template edit shows as a mismatch (docstring). Excluding date and customer is by design; "same text for another customer gets the same hash" is what that hash is for. CLAUDE.md's "modeled on signatures/documents" append-only wording is about no edit routes, not triggers.
  - Missed mitigation: `record_signature` writes an audit row carrying `content_hash`, `signature_id`, `signer_name` (`manager.py:~1230-1237`), and `audit_log` is trigger-protected. A direct edit to the `signatures` row is therefore detectable by comparing it to the audit row. The tamper needs DB access, as they say.
  - Residual: an attacker with DB access can also edit the stored hash. Same trust boundary as every non-audit table. Hardening (triggers on `signatures`, `documents`, `case_notes`) is cheap but Low.
- **SG3 (duplicate signatures, free-text role) → CONFIRMED, Low.** **SG4 (no note length cap) → CONFIRMED, Low-nit;** I did not check whether the web form caps it.
- **SG5 → PLAUSIBLE, Low, not a defect; SG6 → agree REFUTED.**
- **Code-reviewer, QA, compliance:** no change.

## What the team missed
Nothing new. Note: `ip_address` showing `testclient` is the harness; with `AMLKIT_BEHIND_PROXY` unset in production the stored IP would be the proxy's. Not checked, no evidence either way.

## Open (unchanged otherwise)
High: DB1/CS-28. Medium-High: FZ1, NT1. Medium: FG3, FG4/delisting cascade, CS-27 look-back, SS2, DS1/FG1, RS1, RX1, ED3 (+ED1/ED2), SO1, RL1, MA1/LM1, RP1, SS5, CR1, TD1, TX1, CL1, N3c, QU1, PC1b, CS-13, CS-14, 3.1, RT1. Medium-Low or Low-Medium: SG1, DC1, DC2, KY2, KY4, KY1 (policy), SC1, RA1, RX2, CH1, VE1, CAL1-3, FZ2, FG2a, AI1, AI2, LV1. Low: SG2-SG5, DC3-DC6, KY3, RA2, PO1, PO6, BO1, ED4, ED5, CO2, CAL4, FZ3, AI3, AI4, LV2.

## BLOCKED / not checked
- No re-run of red-team's or mlro-user's drivers; verified by reading master only.
- Runtime cascade with review rows plus freeze plus report; web signature form and notes tab; real client-IP capture behind the proxy.
- Legal view of e-signature/consent evidence (no corpus). Full suite not run (`test_entrypoint.py` fails under an `rm` shim).

## Files and commit
`reports/daily/2026-12-18/skeptic.md`, branch `routine/2026-12-18-skeptic`; SHA in the final reply.

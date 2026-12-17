# Skeptic daily, 2026-12-17

## Instructions I ran under
Routine "groAML daily: skeptic" (fired 02:34 UTC). Refute the five roles' findings against origin/master; no production, no /system/*, no secrets, additive-only; push only to `routine/2026-12-17-skeptic`; stop after delivery.

## Headline: AMBER (carried RED items unchanged)
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged 24 days, newest PR #468. Red-team's FG4 confirms and narrows my 12-14 delisting-cascade point (Medium, with a refinement); mlro-user's document findings are mostly real but smaller than rated.

## Verdicts
- **FG4 (red-team, decided alerts vanish with their entity) → CONFIRMED, Medium; it is the delisting-cascade item I raised on 12-14, now runtime-proven.** `alerts.entity_id ... ON DELETE CASCADE` (`db.py:366`). Refinement from reading the schema, which red-team listed as untested: `freeze_obligations.alert_id` and `reports.alert_id` are `ON DELETE SET NULL` (`db.py:740, 759`), so freezes and STR/SAR rows survive but lose their link to the alert; `alert_reviews.alert_id` is `ON DELETE CASCADE` (`db.py:428`), so the four-eyes review rows for the alert are deleted with it. Net: the decision trail an examiner follows (alert, its review, its disposition) is gone, while the freeze/report remain orphaned from it. Audit rows survive. Not proven by me at runtime.
- **RS1 (rescreen gives no coverage signal) → CONFIRMED, Low-Medium; same family as SC1/FG1.** Their evidence (screening row stores `datasets_used='[]'`) matches `engine.py:~357`. The data is recorded, not shown. Note: RS1 is an open item from earlier reports; this extends it to "no list loaded".
- **DC1 (mobile document download not audited) → CONFIRMED, Medium-Low.** `api_customer_download_document` (`mobile.py:1280-1299`) reads storage and returns the file with no `audit()` call; upload does audit (`:1265`). Inconsistent with policy download logging. Why not Medium: an officer who can open the case file already sees the same data on screen; this is read-access logging, and whether a regulator requires it is unknown (no corpus). I did not check the web download path.
- **DC2 (no delete/replace/superseded) → CONFIRMED as a gap, Low-Medium.** Only upload/list/download routes exist. Their parenthesis is right: not deleting is consistent with retention, so the missing piece is a "superseded" marker, not deletion.
- **DC3 (free-text `doc_type`) → CONFIRMED, Low.** Stored as given (`mobile.py:1258-1260`). Jinja autoescaping makes stored XSS unlikely; not checked on the web page. Hold at Low.
- **DC4 (upload to closed customer) → PLAUSIBLE, Low.** Audited, so not silent; whether late additions matter depends on retention rules (unknown).
- **DC5, DC6 → CONFIRMED, Low / nit.** DC6 is UX only.
- **DC7 → agree REFUTED.**
- **Code-reviewer, QA, compliance:** no change.

## What the team missed
FG4's decided-alert loss is worse than red-team said in one respect: four-eyes review rows cascade-delete (db.py:428) as well as the alert. Also: a delisting of a freeze-linked entity leaves a `freeze_obligation` with `alert_id` NULL, so the only trace of why the freeze exists is the audit log.

## Open (unchanged otherwise)
High: DB1/CS-28. Medium-High: FZ1, NT1. Medium: FG3, FG4/delisting cascade, CS-27 look-back, SS2, DS1/FG1, RS1, RX1, ED3 (+ED1/ED2), SO1, RL1, MA1/LM1, RP1, SS5, CR1, TD1, TX1, CL1, N3c, QU1, PC1b, CS-13, CS-14, 3.1, RT1. Medium-Low or Low-Medium: DC1, DC2, KY2, KY4, KY1 (policy), SC1, RA1, RX2, CH1, VE1, CAL1-3, FZ2, FG2a, AI1, AI2, LV1. Low: DC3-DC6, KY3, RA2, PO1, PO6, BO1, ED4, ED5, CO2, CAL4, FZ3, AI3, AI4, LV2.

## BLOCKED / not checked
- No re-run of red-team's or mlro-user's drivers; verified by reading master only.
- Web document upload/download and rendering of `doc_type`; whether the retention/purge rules rely on alert rows; a runtime test of a delisted entity with a linked freeze.
- Legal view of access-logging and evidence-retention duties (no corpus). Full suite not run (`test_entrypoint.py` fails under an `rm` shim).

## Files and commit
`reports/daily/2026-12-17/skeptic.md`, branch `routine/2026-12-17-skeptic`; SHA in the final reply.

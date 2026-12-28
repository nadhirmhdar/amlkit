# Skeptic daily, 2026-12-28

## Instructions I ran under
Routine "groAML daily: skeptic" (fired 02:34 UTC). Refute the five roles' findings against origin/master; no production, no /system/*, no secrets, additive-only; push only to `routine/2026-12-28-skeptic`; stop after delivery.

## Headline: AMBER (carried RED items unchanged)
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged 35 days, newest PR #468. mlro-user's case-notes check is clean on injection and tenancy; its four low findings are all real on master, with NO4 rated one notch too high.

## Verdicts
- **NO1 (no size cap on a note) → CONFIRMED, Low.** `add_case_note` (`cases/manager.py:1247-1278`) checks only "not empty" and tenant ownership, then inserts. The web route (`routers/customers.py:639-653`) and the mobile route (`mobile.py:1041`) both call this one function, so a cap is a one-place fix covering both channels. A 200,000-character note grows the customer page (queries.py:823 loads all notes into the page).
- **NO2 (notes cannot be corrected or withdrawn) → CONFIRMED, Low; consistent with an evidence trail.** No edit/delete route exists (grep of `routers/` and `mobile.py`). The gap is only the missing "entered in error" correction and a hint that notes are permanent. Same family as the "no correction path" items (DC2, KY2 in reverse).
- **NO3 (notes on a closed customer, no warning) → CONFIRMED, Low.** `add_case_note` has no customer-status check. Arguably a feature (post-offboarding record, retention analysis); the point is that closure does not freeze the file.
- **NO4 (case notes not append-only at DB level; audit row holds only the note id) → CONFIRMED as code, Low-Medium; "medium" is generous.** `audit(..., {"note_id": cur.lastrowid})` at `manager.py:1275-1276` carries no text and no hash, and the schema (`db.py:486`) defines no trigger on `case_notes`. Not reachable from the app (no UPDATE route), so exploiting it needs database access. It is the same finding as SG2/SG-family: signatures record a content hash in the audit row, notes do not. A fix that matches existing practice is to add `content_hash` to the audit detail; a trigger would additionally need a migration (outside additive-only scope for this role).
- **NO5 → agree REFUTED** (escaping, tenant check, anonymous and CSRF-less posts fail).
- **New small point, not raised by anyone: authorship is a name string.** `add_case_note(author=session.operator_name)` stores the display name, not the operator id. Two operators with the same name, or a later rename, make authorship ambiguous in the case file. Low; I did not check whether operator names are unique per org. Not tested.
- **Red-team (no probe, nothing new) → NOTED.** Ten open items unchanged.
- **Code-reviewer, QA, compliance:** no change.

## What the team missed
Whether case notes feed the STR/SAR narrative or customer PDF: mlro-user did not look, and neither did I. If they do, NO4 and NO1 matter more (an unbounded or silently editable note inside a filed report's evidence).

## Open (unchanged otherwise)
High: DB1/CS-28. Medium-High: FZ1, NT1. Medium: FG5, FG3, FG4/delisting cascade, RK1, RK2, TH1, TH2, TH4, CS-27 look-back, SS2, DS1/FG1, RS1, RX1, ED3 (+ED1/ED2), SO1, RL1, MA1/LM1, RP1, SS5, CR1, TD1, TX1, CL1, N3c, QU1, PC1b, CS-13, CS-14, 3.1, RT1. Medium-Low or Low-Medium: NO4, SL3, AP3, LK1, LK4, IDLE1, purge-guard bypass, TH3, SG1, DC1, DC2, KY2, KY4, KY1 (policy), SC1, RA1, RX2, CH1, VE1, CAL1-3, FZ2, FG2a, AI1, AI2, LV1. Low: NO1-NO3, NO6 (author is a name string), SL1, SL2, SL4, AP4, AP5, FB1-FB3, LK3, MB7, MB8, CSV2-CSV4, RK3, SG2-SG5, DC3-DC6, KY3, RA2, PO1, PO6, BO1, ED4, ED5, CO2, CAL4, FZ3, AI3, AI4, LV2.

## BLOCKED / not checked
- No re-run of mlro-user's driver; verified by reading `manager.py`, the two routes and `db.py` on master.
- Whether notes appear in exports or reports; uniqueness of operator names; rendering of very long notes.
- Legal view of case-file immutability and retention (no corpus). Full suite not run (`test_entrypoint.py` fails under an `rm` shim).

## Files and commit
`reports/daily/2026-12-28/skeptic.md`, branch `routine/2026-12-28-skeptic`; SHA in the final reply.

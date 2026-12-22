# Skeptic daily, 2026-12-22

## Instructions I ran under
Routine "groAML daily: skeptic" (fired 02:34 UTC). Refute the five roles' findings against origin/master; no production, no /system/*, no secrets, additive-only; push only to `routine/2026-12-22-skeptic`; stop after delivery.

## Headline: AMBER (carried RED items unchanged)
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged 29 days, newest PR #468. Red-team's FG5 (a refresh deletes alerts with no org-visible trace) is confirmed from the code and lifts the FG3/FG4 cluster; mlro-user's CSV check is a clean negative result.

## Verdicts
- **FG5 (red-team: no trace of cascade-deleted alerts) → CONFIRMED, Medium (they said low-medium).** `loader.load()` (`ingest/loader.py:~158-195`) computes `removed_ids`, deletes the entities, then writes one `dataset.refresh` audit row with `org_id=None` and detail `{entities, names, licence}`. The removed count and ids are known at that point and are not recorded; no org-scoped audit row or notification is written for the alerts that vanish with them. I rate it above them because it turns FG4 from "data lost" into "data lost with nothing to show it was lost": the MLRO cannot learn it from the app, and the shared audit row does not say it either. The one-line fix (log `len(removed_ids)` and the ids in the `dataset.refresh` detail) is trivially additive.
- **Design comment (red-team) → CONFIRMED, and it is a stale-assumption flag.** The comment at `loader.py:~158-162` justifies the cascade as "an acceptable edge case: if a designation was actively disputed, the compliance officer should have dispositioned it before delisting". That reasoning covers a genuine delisting of a disputed alert. It does not hold for (a) FG3 shrunken refreshes, (b) decided alerts (`true_positive`, `escalated`, closed `false_positive`) and their review rows, which are deleted too, or (c) the `dataset.refresh` row being the only record. So the comment is the evidence the cascade was intended for a narrower case than it now covers.
- **CSV1 (formula injection closed) → CONFIRMED as a clean result, agree GREEN.** Escaping is a shared helper (`api/csv_utils._escape_csv_formula`) applied to headers and cells in the mobile `_csv` writer (`mobile.py:1535-1536`) and the audit export (`:1911-1914`); web exports use the same helper per their run. Residual: I did not read every export path; mlro-user covered them by byte inspection, not in Excel.
- **CSV2 (apostrophe prefix on legitimate `-`/`+` values) → CONFIRMED, Low, expected trade-off.**
- **CSV3 (free-text assignee) → CONFIRMED, Low; same as LV2 (already open).**
- **CSV4 (audit export JSON starts with `{`) → PLAUSIBLE, Low; untested row types.**
- **Code-reviewer, QA, compliance:** no change.

## What the team missed
The FG cluster now has five findings (FG1 gate, FG3 shrink, FG4 cascade, FG5 no trace, purge-guard bypass) with one common cause: the loader treats "source says fewer entities" as authoritative and silent. A single change fixes most: a proposed-diff stage. `load()` computes `removed_ids`; if any have alerts, or the shrink exceeds a threshold, refuse the delete, keep the alerts, mark the entities delisted, write an org-scoped audit row per affected alert and notify the MLRO. That covers FG3, FG4, FG5 and the purge bypass together.

## Open (unchanged otherwise)
High: DB1/CS-28. Medium-High: FZ1, NT1. Medium: FG5, FG3, FG4/delisting cascade, RK1, RK2, TH1, TH2, TH4, CS-27 look-back, SS2, DS1/FG1, RS1, RX1, ED3 (+ED1/ED2), SO1, RL1, MA1/LM1, RP1, SS5, CR1, TD1, TX1, CL1, N3c, QU1, PC1b, CS-13, CS-14, 3.1, RT1. Medium-Low or Low-Medium: purge-guard bypass, TH3, SG1, DC1, DC2, KY2, KY4, KY1 (policy), SC1, RA1, RX2, CH1, VE1, CAL1-3, FZ2, FG2a, AI1, AI2, LV1. Low: CSV2-CSV4, RK3, SG2-SG5, DC3-DC6, KY3, RA2, PO1, PO6, BO1, ED4, ED5, CO2, CAL4, FZ3, AI3, AI4, LV2.

## BLOCKED / not checked
- No re-run of red-team's or mlro-user's drivers; verified by reading master (`loader.py`, `mobile.py`).
- Real EOCN/UN truncated-page behaviour (needs fixtures); every web export route (mlro-user's byte check not reproduced); CSVs opened in a spreadsheet.
- Legal view of record-retention for deleted alerts (no corpus). Full suite not run (`test_entrypoint.py` fails under an `rm` shim).

## Files and commit
`reports/daily/2026-12-22/skeptic.md`, branch `routine/2026-12-22-skeptic`; SHA in the final reply.

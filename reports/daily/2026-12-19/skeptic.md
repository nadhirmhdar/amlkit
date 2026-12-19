# Skeptic daily, 2026-12-19

## Instructions I ran under
Routine "groAML daily: skeptic" (fired 02:34 UTC). Refute the five roles' findings against origin/master; no production, no /system/*, no secrets, additive-only; push only to `routine/2026-12-19-skeptic`; stop after delivery.

## Headline: AMBER (carried RED items unchanged)
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged 26 days, newest PR #468. FG4 is now runtime-proven (agree Medium). mlro-user's TH1 (threshold 1.0) is real but rated "high"; I rate it Medium, because it is a deliberate MLRO-only setting with a stated range, and TH2's audit gap is the sharper half.

## Verdicts
- **FG4 cascade (red-team runtime) → CONFIRMED, Medium; consistent with my schema reading of 12-17/12-18.** Their run: true_positive alert, review row and report gone or orphaned after `loader.load()` of a list without the entity; audit_log grew 4 to 5. Freeze obligation case still untested (they could not seed one); that rests on `db.py:759` SET NULL. Nothing new to add except: this is the same defect as the 12-14 delisting cascade, now with three independent confirmations (my reading, schema map, runtime).
- **TH1 (threshold 1.0/0.999 accepted; near-miss name clears) → CONFIRMED as behaviour, Medium; "high" is inflated.**
  - Code: both routes (`routers/admin.py:~310-340`, `api/mobile.py:~1565-1580`) are MLRO-only and accept `MIN_ALERT_THRESHOLD <= x <= 1.0`; the admin page states the 0.5-1.0 range (`admin.html:149-157`) and shows "Currently overridden". The range is deliberate and tested (L-22 note in `queries.py:~1110`).
  - The repro is credible: country/DOB penalties and fuzzy scoring mean a missing middle name scores below 1.0, so at 1.0 it is dropped (same mechanism as NT1; engine only keeps `score >= threshold`, `engine.py:~320`).
  - Why Medium: setting it needs the accountable MLRO; the control is stated, visible on the admin page, and reversible. What is real: a ceiling that disables fuzzy matching is almost never legitimate, there is no warning on screening pages, and `low_confidence` does not reflect a raised threshold. Fix: ceiling ~0.95 or a confirm step plus a banner.
- **TH2 (audit holds only the new value; reset to default writes no audit row) → CONFIRMED, Medium.** `org.threshold_set` audits `{"threshold": value}` only (`admin.py:336`, `mobile.py:1581`), and the `None` branch returns before any `audit()` call on both web (`admin.py:326`) and mobile (`mobile.py:1572`) paths. The old value and the reset are not recorded. Together with TH1 this is the audit gap I would fix first: raising and lowering back leaves one row with no "from".
- **TH3 (MLRO sets another operator's password directly, no forced change) → CONFIRMED, Low-Medium; same family as RA1.** `admin.py:385-401` sets a chosen password and audits with `None` detail. Trusted-admin pattern; the risk is the MLRO knowing a colleague's password. Fix: one-time reset link or a must-change flag, which would also close RA1.
- **TH4 (earlier alerts not flagged as produced under another threshold; rescreen after change unknown) → PLAUSIBLE, Low-Medium.** The setter does not trigger a rescreen (no call in the code I read); not tested.
- **TH5 → agree REFUTED.**
- **Code-reviewer, QA, compliance:** no change, no findings.

## What the team missed
TH1 and NT1 share a mechanism (hard cut at `score >= threshold`, no review band, `engine.py`). Lowering the cost of a near-miss is one change: a review band below the threshold that raises a low-priority alert or at least a `near_misses` count in the result. That would soften TH1, NT1 and the country-mismatch case together.

## Open (unchanged otherwise)
High: DB1/CS-28. Medium-High: FZ1, NT1. Medium: TH1, TH2, FG3, FG4/delisting cascade, CS-27 look-back, SS2, DS1/FG1, RS1, RX1, ED3 (+ED1/ED2), SO1, RL1, MA1/LM1, RP1, SS5, CR1, TD1, TX1, CL1, N3c, QU1, PC1b, CS-13, CS-14, 3.1, RT1. Medium-Low or Low-Medium: TH3, TH4, SG1, DC1, DC2, KY2, KY4, KY1 (policy), SC1, RA1, RX2, CH1, VE1, CAL1-3, FZ2, FG2a, AI1, AI2, LV1. Low: SG2-SG5, DC3-DC6, KY3, RA2, PO1, PO6, BO1, ED4, ED5, CO2, CAL4, FZ3, AI3, AI4, LV2.

## BLOCKED / not checked
- No re-run of red-team's or mlro-user's drivers; verified by reading master only (admin.py, mobile.py, queries.py, admin.html).
- Freeze-obligation cascade at runtime; rescreen after threshold change; whether other callers cache the threshold.
- Legal view on screening-threshold governance (no corpus). Full suite not run (`test_entrypoint.py` fails under an `rm` shim).

## Files and commit
`reports/daily/2026-12-19/skeptic.md`, branch `routine/2026-12-19-skeptic`; SHA in the final reply.

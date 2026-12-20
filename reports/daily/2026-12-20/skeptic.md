# Skeptic daily, 2026-12-20

## Instructions I ran under
Routine "groAML daily: skeptic" (fired 02:34 UTC). Refute the five roles' findings against origin/master; no production, no /system/*, no secrets, additive-only; push only to `routine/2026-12-20-skeptic`; stop after delivery.

## Headline: AMBER (carried RED items unchanged)
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged 27 days, newest PR #468. mlro-user's TH4 "high, lasting gap" is overstated: the refresh job rescreens every org, so the gap is bounded by the refresh cadence (unknown) and the real defect is that a threshold change does not trigger a rescreen. Red-team's purge-guard read is correct.

## Verdicts
- **Red-team purge guards → CONFIRMED by reading, agree Low.** `_purge_blockers` (`cases/manager.py:854-881`): freeze and report guards query `freeze_obligations` and `reports` by `customer_id`/`org_id`, so FG4's SET NULL does not weaken them. The `open_alert` guard joins `alerts` to `screenings`, so an alert deleted by an entity cascade stops blocking. Conditions as they say: closed customer past `retention_until`, `AMLKIT_PURGE_ENABLED` set (off by default), alert removed by FG4. One more point: the `transaction_alerts` arm is unaffected (not tied to entities).
- **TH4 (weakened threshold leaves a lasting gap until manual rescreen) → CONFIRMED as behaviour, rated Medium; "high" REFUTED.**
  - What holds: the threshold setters (`admin.py:~326-336`, `mobile.py:~1572-1581`) write the setting and return; no rescreen is called. A customer cleared at 1.0 stays cleared after restoring 0.85 until something rescreens.
  - What they could not check, and I did: `refresh()` and `refresh_with_progress()` (`cases/scheduler.py:74, 132, 171, 226`) call `rescreen_all` for every active org after loading lists, at the org's stored threshold. The dispatch route is the `/system` refresh job. So after the threshold is restored, the next scheduled refresh catches the customer. The gap is bounded by that cadence, not indefinite. The cadence is a Cloud Scheduler setting I cannot see (compliance lists it as unconfirmed). Also the manual `/admin/rescreen` exists and the admin page offers it.
  - During the weakened period every scheduled rescreen also runs at 1.0, so that exposure is TH1, not TH4.
  - Fix: after any threshold change that lowers it, queue a `rescreen_all` and show a banner; also write the change to audit (TH2).
- **TH1 on web, TH2 on web → CONFIRMED, as already rated (Medium each).** The web setter has the same range check and the same audit-on-set-only behaviour (`admin.py:326-336`): the reset branch (`if not raw`) returns before any `audit()`. No new rating.
- **TH6 → agree REFUTED.**
- **Code-reviewer, QA, compliance:** no change.

## What the team missed
`rescreen_all` after a refresh uses the org's threshold, so a weakened threshold also weakens the daily post-refresh rescreen, i.e. TH1 affects the whole book on every refresh, not only new onboardings. That is why TH1 and TH2 (invisible, unaudited reset) are the pair to fix first, and why the rescreen on change matters less than a ceiling on the value.

## Open (unchanged otherwise)
High: DB1/CS-28. Medium-High: FZ1, NT1. Medium: TH1, TH2, TH4, FG3, FG4/delisting cascade, CS-27 look-back, SS2, DS1/FG1, RS1, RX1, ED3 (+ED1/ED2), SO1, RL1, MA1/LM1, RP1, SS5, CR1, TD1, TX1, CL1, N3c, QU1, PC1b, CS-13, CS-14, 3.1, RT1. Medium-Low or Low-Medium: TH3, SG1, DC1, DC2, KY2, KY4, KY1 (policy), SC1, RA1, RX2, CH1, VE1, CAL1-3, FZ2, FG2a, AI1, AI2, LV1. Low: purge-guard (open_alert), SG2-SG5, DC3-DC6, KY3, RA2, PO1, PO6, BO1, ED4, ED5, CO2, CAL4, FZ3, AI3, AI4, LV2.

## BLOCKED / not checked
- No re-run of red-team's or mlro-user's drivers; verified by reading master (`scheduler.py`, `manager.py`, `admin.py`, `mobile.py`).
- Production refresh cadence and whether the job actually runs daily; a runtime purge test; whether a threshold change should be allowed to lower coverage at all (policy).
- Legal view on screening governance (no corpus). Full suite not run (`test_entrypoint.py` fails under an `rm` shim).

## Files and commit
`reports/daily/2026-12-20/skeptic.md`, branch `routine/2026-12-20-skeptic`; SHA in the final reply.

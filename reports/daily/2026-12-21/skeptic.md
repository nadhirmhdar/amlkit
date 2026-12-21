# Skeptic daily, 2026-12-21

## Instructions I ran under
Routine "groAML daily: skeptic" (fired 02:34 UTC). Refute the five roles' findings against origin/master; no production, no /system/*, no secrets, additive-only; push only to `routine/2026-12-21-skeptic`; stop after delivery.

## Headline: AMBER (carried RED items unchanged)
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged 28 days, newest PR #468. Red-team's purge bypass is now runtime-proven (agree, Low-Medium). mlro-user's RK1/RK2 are real control gaps but both rated "high" on a design the code states; I rate Medium, and RK4 is refuted.

## Verdicts
- **Purge guard bypass via FG4 (red-team runtime) → CONFIRMED, Low-Medium; agree.** Matches my 12-20 reading of `_purge_blockers` (`cases/manager.py:854-881`): the `open_alert` arm joins `alerts`, so a cascade-deleted alert drops the guard. Their dry run shows `open_alert` before and purgeable after. Needs `AMLKIT_PURGE_ENABLED`, a closed customer past retention, and FG4. This is a fourth FG4 consequence; one fix (keep the alert) covers all.
- **RK1 (officer lowers high to low with a 10-char filler reason, no approval) → CONFIRMED as behaviour, Medium; "high" inflated.**
  - Code: the mobile risk-factors route (`api/mobile.py:~890-975`) computes a dry-run projection and requires `MIN_DOWNGRADE_REASON` (10) characters for any downgrade; the change is audited with `old`, `new`, `downgrade: true` and the reason (`mobile.py:~975`). There is no approval step and no role gate beyond a session; mlro-user drove it as an officer. The reason check is length only, as they say (same as the 10-char notes elsewhere).
  - The control exists and is recorded; what is missing is a second person for a high-to-low change. Policy question as well as bug: the design chose reason-plus-audit over four-eyes for risk.
  - Their "next review 3 years out" is not verified and probably wrong: event-driven reassessments call `save(..., carry_next_review=True)` (`manager.py:1873, 1935`; `model.py:199, 239-245`), so the review date is carried forward, not reset on a factor edit. I did not run it.
- **RK2 (officer replaces country risk with `standard` on an IR PEP; rating high to medium) → CONFIRMED, Medium.** The `jurisdiction_tier` is a caller-supplied input (`validate_risk_inputs`, `risk/model.py:~75-111, 163-166`), not derived from nationality at reassessment time, so any session can override it, and the score drops 60 points. Mitigations they noted: the PEP flag still triggers EDD regardless of band (`risk/model.py:~190`, `ruleset.yaml` edd_triggers); and the downgrade needs a reason and is audited. What the override removes is the `high_risk_jurisdiction` EDD trigger (blacklist/greylist only). Fix: derive the tier from nationality/residence and make an override MLRO-only with evidence.
- **RK3 (periodic review ignores a requested rating on `no_change`) → CONFIRMED, Low.** Silent ignore; not checked in code.
- **RK4 (PEP next review 12 months, not 24) → REFUTED as a defect.** The initial review date is set at onboarding from the high rating and then carried forward by event-driven reassessments (`model.py:199`; `manager.py:1873, 1935`); only a completed periodic review resets it. Not a ruleset conflict.
- **RK5 → agree REFUTED.**
- **Code-reviewer, QA, compliance:** no change.

## What the team missed
RK1/RK2 sit beside TH1 (threshold) and RA1/TH3 (password): each is a one-person control change with a 10-character or no justification. The pattern is "configuration that weakens a control needs one MLRO signature". A shared guard (MLRO-only or pending MLRO approval for threshold up, tier override, high-to-low downgrade) is cheaper than four separate fixes.

## Open (unchanged otherwise)
High: DB1/CS-28. Medium-High: FZ1, NT1. Medium: RK1, RK2, TH1, TH2, TH4, FG3, FG4/delisting cascade, CS-27 look-back, SS2, DS1/FG1, RS1, RX1, ED3 (+ED1/ED2), SO1, RL1, MA1/LM1, RP1, SS5, CR1, TD1, TX1, CL1, N3c, QU1, PC1b, CS-13, CS-14, 3.1, RT1. Medium-Low or Low-Medium: purge-guard bypass, TH3, SG1, DC1, DC2, KY2, KY4, KY1 (policy), SC1, RA1, RX2, CH1, VE1, CAL1-3, FZ2, FG2a, AI1, AI2, LV1. Low: RK3, SG2-SG5, DC3-DC6, KY3, RA2, PO1, PO6, BO1, ED4, ED5, CO2, CAL4, FZ3, AI3, AI4, LV2.

## BLOCKED / not checked
- No re-run of red-team's or mlro-user's drivers; verified by reading master (`mobile.py`, `risk/model.py`, `ruleset.yaml`, `manager.py`).
- Whether any role gate sits on the risk-factors route (read from the handler body only); the web risk form; whether `next_review_date` stays after a downgrade at runtime; downgrades appearing on an MLRO queue.
- Legal view of risk-rating governance (no corpus). Full suite not run (`test_entrypoint.py` fails under an `rm` shim).

## Files and commit
`reports/daily/2026-12-21/skeptic.md`, branch `routine/2026-12-21-skeptic`; SHA in the final reply.

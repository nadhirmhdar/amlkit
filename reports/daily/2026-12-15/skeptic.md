# Skeptic daily, 2026-12-15

## Instructions I ran under
Routine "groAML daily: skeptic" (fired 02:34 UTC). Refute the five roles' findings against origin/master; no production, no /system/*, no secrets, additive-only; push only to `routine/2026-12-15-skeptic`; stop after delivery.

## Headline: AMBER (carried RED items unchanged)
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged for 22 days, newest PR #468. Two new findings, both real but modest: SC1 (Low-Medium) and RA1 (Low-Medium; mlro-user said medium).

## Verdicts
- **RA1 (mlro-user, reactivation restores the old password) → CONFIRMED, Low-Medium.** `admin_reactivate_operator` (`api/routers/admin.py:563-591`) only runs `UPDATE operators SET is_active=1`; deactivate (`:523-560`) does not clear `password_hash`, and no must-change flag exists in the code. Old sessions stay revoked (`revoke_sessions_for`). Why not Medium: an MLRO can already call the password-reset action (`admin.py:~385-401`) before reactivating, the actor is an MLRO acting deliberately, and a reactivated MLRO still hits MFA. It bites officers (no MFA). Fix: reactivation forces a reset. Not run by me; read from code and consistent with their driver log.
- **RA2 (no preview of what returns; audit detail is None) → CONFIRMED, Low.** Audit call passes `None` detail (`admin.py:588`); the object id is recorded, so "who reactivated whom" is answerable, only the context is thin. Pairs with LV1.
- **RA3 → agree REFUTED.**
- **SC1 (red-team, `clear: true` when no list is loaded) → CONFIRMED as behaviour, rated Low-Medium (red-team: medium-low, so we agree).** `engine.screen` sets clear from hits only; `api_screen` (`mobile.py:~555-577`) returns `clear/candidates/hits` with no coverage field. Mitigation they didn't note: when a name is searchable, `_persist` records `datasets` (`engine.py:~357`), so the stored screening shows which lists were used (empty here). The gap is the response and UI, not the evidence trail. Production always has lists loaded, so the empty case is a fresh/broken deploy; the stale-but-populated case is FG1/DS1 again. Same fix family (coverage + `incomplete` in the result).
- **Code-reviewer, QA, compliance:** no change, no findings. Agree.

## What the team missed
Nothing new. RA1 and LV1 together: a reactivated leaver regains old password and old assignments; both stem from deactivation being a flag with no state cleanup.

## Open (unchanged otherwise)
High: DB1/CS-28. Medium-High: FZ1, NT1. Medium: FG3, CS-27 look-back, SS2, DS1/FG1, RS1, RX1, ED3 (+ED1/ED2), SO1, RL1, MA1/LM1, RP1, SS5, CR1, TD1, TX1, CL1, N3c, QU1, PC1b, CS-13, CS-14, 3.1, RT1. Low-Medium: RA1, SC1, delisting cascade, RX2, CH1, VE1, CAL1-3, FZ2, FG2a, AI1, AI2, LV1. Low: RA2, PO1, PO6, BO1, ED4, ED5, CO2, CAL4, FZ3, AI3, AI4, LV2.

## BLOCKED / not checked
- No re-run of red-team's probe or mlro-user's driver; verified by reading master only.
- Web `/screen` page not checked for SC1; MLRO reactivation and MFA state after it (mlro-user also unchecked); whether the mobile app checks staleness before trusting `clear`.
- Legal reading of retention/alert rules (no corpus). Full suite not run (`test_entrypoint.py` fails under an `rm` shim).

## Files and commit
`reports/daily/2026-12-15/skeptic.md`, branch `routine/2026-12-15-skeptic`; SHA in the final reply.

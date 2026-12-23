# Skeptic daily, 2026-12-23

## Instructions I ran under
Routine "groAML daily: skeptic" (fired 02:34 UTC). Refute the five roles' findings against origin/master; no production, no /system/*, no secrets, additive-only; push only to `routine/2026-12-23-skeptic`; stop after delivery.

## Headline: AMBER (carried RED items unchanged)
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged 30 days, newest PR #468. Red-team ran no new probe (consolidation table; I agree with it, with severity differences below). mlro-user's sign-in check is clean, but its MB6 premise ("sessions last 14 days") is wrong, and checking it turned up a different defect: the idle timeout is never refreshed.

## Verdicts
- **Red-team consolidation table → AGREE on facts; severity differences:** FG3 (shrunken refresh accepted) and FG5 (no org-visible trace) I rate Medium, theirs medium-low and low-medium, for the reasons in my 12-14 and 12-22 reports (cascade deletes alerts and four-eyes rows; nothing records it). FG1/SC1/RS1 Low-Medium to Medium-Low; VE1 Low-Medium, BO1 Low, TK1 Low, PW1 Low: agree. Their suggested order (FG4+FG3, then FG1+SC1) is the one I would use.
- **New: idle timeout is never refreshed (found while checking MB6) → CONFIRMED by reading, Low-Medium; functional, not security.**
  - `create_session` writes `last_active = now` at login (`auth.py:~303`). `current_session` rejects a session whose `last_active` is older than `IDLE_TIMEOUT_HOURS` (8, overridable by `AMLKIT_IDLE_TIMEOUT_HOURS`) (`auth.py:380-385`).
  - `update_session_activity` (`auth.py:395-401`) is the only code that moves `last_active` forward, and `grep -rn update_session_activity amlkit tests scripts` finds only its definition: nothing calls it. (`last_active` appears in no other non-schema code.)
  - Consequence: the "14 day" session lifetime (`SESSION_LIFETIME`, `auth.py:51`) is not reachable; every session, web and mobile, dies 8 hours after sign-in whether or not the user is active, and MLROs must re-enter TOTP then (unless the trusted-device cookie applies). That is safe-direction (tighter than documented) but the p14 "idle" behaviour is not what the code comment describes, and it will annoy users and produce confusing "signed out" reports. It also means mlro-user's MB6 (a stolen mobile token works 14 days) is not true in practice: 8 hours.
  - Not tested at runtime; I did not find a middleware that calls the function under a different name. A quick runtime check (login, wait or backdate, call an endpoint) would settle it.
- **MB6 (session 14 days) → PARTLY REFUTED.** The 14 days is the absolute expiry; the effective cap is 8 hours by the point above. Severity moot.
- **MB7 (5 wrong TOTP codes lock the MLRO for 15 minutes) → CONFIRMED, Low, accepted trade-off.** `auth.py:947-948, 1074-1075`; each miss and the lock are audited. Someone with the password can force a bounded denial; the alternative is unbounded guessing.
- **MB8 (nobody is told of a lockout) → CONFIRMED, Low.** Only the audit row records it.
- **MB3, MB4, MB5 → agree REFUTED.**
- **Code-reviewer, QA, compliance:** no change, no findings.

## What the team missed
Nothing material beyond the idle-timeout point above. It is a real example of the "stale comment vs runtime behaviour" family: the code says "idle timeout (p14)", the effective behaviour is an absolute 8-hour login lifetime.

## Open (unchanged otherwise)
High: DB1/CS-28. Medium-High: FZ1, NT1. Medium: FG5, FG3, FG4/delisting cascade, RK1, RK2, TH1, TH2, TH4, CS-27 look-back, SS2, DS1/FG1, RS1, RX1, ED3 (+ED1/ED2), SO1, RL1, MA1/LM1, RP1, SS5, CR1, TD1, TX1, CL1, N3c, QU1, PC1b, CS-13, CS-14, 3.1, RT1. Medium-Low or Low-Medium: IDLE1 (idle timeout never refreshed), purge-guard bypass, TH3, SG1, DC1, DC2, KY2, KY4, KY1 (policy), SC1, RA1, RX2, CH1, VE1, CAL1-3, FZ2, FG2a, AI1, AI2, LV1. Low: MB7, MB8, CSV2-CSV4, RK3, SG2-SG5, DC3-DC6, KY3, RA2, PO1, PO6, BO1, ED4, ED5, CO2, CAL4, FZ3, AI3, AI4, LV2.

## BLOCKED / not checked
- No re-run of red-team's or mlro-user's drivers; IDLE1 verified by reading master (`auth.py`) and grep only, not at runtime.
- Real HTTP rate limits; backup codes and the trusted-device cookie; whether any middleware outside `amlkit/` (deploy config) refreshes activity.
- Legal view of session-timeout expectations (no corpus). Full suite not run (`test_entrypoint.py` fails under an `rm` shim).

## Files and commit
`reports/daily/2026-12-23/skeptic.md`, branch `routine/2026-12-23-skeptic`; SHA in the final reply.

# Skeptic daily, 2026-12-27

## Instructions I ran under
Routine "groAML daily: skeptic" (fired 02:34 UTC). Refute the five roles' findings against origin/master; no production, no /system/*, no secrets, additive-only; push only to `routine/2026-12-27-skeptic`; stop after delivery.

## Headline: AMBER (carried RED items unchanged)
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged 34 days, newest PR #468. The only new input is mlro-user's alert-ageing check: its code facts are right, but SL1 and SL2 sit in a function nothing calls, so their severity is overstated; the real finding is that no ageing view exists (SL3).

## Verdicts
- **SL1 (SLA breach count excludes `pending_review`) → CONFIRMED as code, Low; "medium" is inflated.** `queries.py:~438-441` counts `status='open' AND created_at < thirty_days_ago`. A four-eyes dismissal waiting 45 days is not counted. True, but `dashboard_kpis` is dead code (see SL3), so nothing user-facing is wrong today. It becomes Medium only if someone wires the function to a page without fixing the predicate.
- **SL2 (`alerts_closed_7d` counts a proposed dismissal as closed) → CONFIRMED as code, Low.** `queries.py:~444-447` counts `dispositioned_at >= seven_days_ago` with no status filter; the same dead-code caveat applies.
- **SL3 (KPI function not wired to any page; no ageing view; 30-day threshold hard-coded) → CONFIRMED, Medium-Low.** `grep -rn "dashboard_kpis\|sla_breaches\|alerts_closed_7d" amlkit tests` finds the definition (`queries.py:388`), its docstring example and `tests/test_dashboard_kpis.py` only. So the product has a tested KPI function that no operator can see: an MLRO has no in-app view of alert age or the four-eyes backlog. Whether that is a duty gap I cannot say without the corpus: the 30-day figure is a house convention, not a statutory timeframe I can cite; TFS actions run on much shorter clocks (the freeze and reporting timelines in my earlier FZ1 notes), so a single 30-day threshold would not be the right control for those anyway. I did not find another ageing view (a grep for "overdue/ageing/older than" in routes and templates is listed below only as "not exhaustively reviewed").
- **SL4 (no age column in the queue; PLAUSIBLE) → NOT VERIFIED.** mlro-user read the template source only; I did not render it. Low, informational.
- **SL5 → agree REFUTED** (web and mobile counts agree).
- **Pattern note (stale-comment family):** the docstring documents `sla_breaches` as "alerts open > 30 days" and the module title cites "Phase 4, Item 4", suggesting an intended dashboard that was never connected. Same family as IDLE1 (`update_session_activity` defined, never called): behaviour described in code that no code path exercises.
- **Red-team (no probe, none new) → NOTED.** Ten open items unchanged.
- **Code-reviewer, QA, compliance:** no change.

## What the team missed
Two helper functions in this codebase are now known to be defined, documented and unused: `update_session_activity` and `dashboard_kpis`. A one-off "unreferenced public function" sweep (vulture or a grep for `def` names with a single occurrence) would find the rest cheaply and is the efficient way to catch this family; I have not run one.

## Open (unchanged otherwise)
High: DB1/CS-28. Medium-High: FZ1, NT1. Medium: FG5, FG3, FG4/delisting cascade, RK1, RK2, TH1, TH2, TH4, CS-27 look-back, SS2, DS1/FG1, RS1, RX1, ED3 (+ED1/ED2), SO1, RL1, MA1/LM1, RP1, SS5, CR1, TD1, TX1, CL1, N3c, QU1, PC1b, CS-13, CS-14, 3.1, RT1. Medium-Low or Low-Medium: SL3, AP3, LK1, LK4, IDLE1, purge-guard bypass, TH3, SG1, DC1, DC2, KY2, KY4, KY1 (policy), SC1, RA1, RX2, CH1, VE1, CAL1-3, FZ2, FG2a, AI1, AI2, LV1. Low: SL1, SL2, SL4, AP4, AP5, FB1-FB3, LK3, MB7, MB8, CSV2-CSV4, RK3, SG2-SG5, DC3-DC6, KY3, RA2, PO1, PO6, BO1, ED4, ED5, CO2, CAL4, FZ3, AI3, AI4, LV2.

## BLOCKED / not checked
- No re-run of mlro-user's driver; verified by reading `queries.py` and grepping `amlkit/` and `tests/` on master.
- Other possible ageing views (not exhaustively reviewed); a rendered alert queue; the super-admin console.
- Legal basis for any alert-ageing duty (no corpus). Full suite not run (`test_entrypoint.py` fails under an `rm` shim).

## Files and commit
`reports/daily/2026-12-27/skeptic.md`, branch `routine/2026-12-27-skeptic`; SHA in the final reply.

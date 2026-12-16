# Skeptic daily, 2026-12-16

## Instructions I ran under
Routine "groAML daily: skeptic" (fired 02:34 UTC). Refute the five roles' findings against origin/master; no production, no /system/*, no secrets, additive-only; push only to `routine/2026-12-16-skeptic`; stop after delivery.

## Headline: AMBER (carried RED items unchanged)
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged 23 days, newest PR #468. New: SC1 extended to the web page (red-team) and a KYT disposition set (mlro-user). KY5 is refuted, KY1 is a stated design choice, KY2 is real.

## Verdicts
- **SC1 web page (red-team) → CONFIRMED, Low-Medium; agree with their medium-low.** Same root as yesterday (clear derived from hits only, `engine.py:~330`); the probe shows no warning text on `/screen`. Their own caveat stands: I did not check for a global banner. Production always has lists, so exposure is a fresh or broken deploy plus FG1/DS1. No change in rating.
- **KY5 (structuring fired once on 9,500/9,400/9,300) → REFUTED as a defect; it is the rule working.** `kyt.py:206-262`: the rule sums same-direction cash postings below 55,000 AED in a 7-day window, needs count >= 2 and total >= threshold. 9,500+9,400+9,300 = 28,200 alone would not fire. The earlier 40,000 AED posting (same customer, under threshold) lifts 40,000+9,500+9,400 = 58,900, so it fires on the 9,400 posting. 9,500 alone gives 49,500 (no). The 9,300 posting is suppressed because an open structuring alert exists (`kyt.py:~209-213`, "extend the same pattern"). Presumably the 40,000 posting was cash; I did not check mlro-user's log. What stands: the alert does not tell a reader why it fired (their "rule-explanation line" ask), Low.
- **KY1 (no four-eyes on KYT) → REFUTED as a bug; open as a policy question, Low-Medium.** `kyt.py:9-15` and `manager.py:1156-1158` state the scope choice. Not an oversight. Whether one officer should close a high `large_cash` alone is a compliance call, not something code can settle; the 10-char note rule already exists for false positives (`MIN_DISPOSITION_NOTE = 10`, `manager.py:1149`). Their "medium" is inflated.
- **KY2 (closed KYT alert can be re-dispositioned, last decision wins) → CONFIRMED, Medium-Low.** `disposition_transaction_alert` (`manager.py:1152-1185`) checks only org ownership, then `UPDATE` with no status guard, same family as compliance's F-1 for sanctions alerts. History survives in the audit trail (`transaction_alert.disposition` row with status and note), so it is not silent tampering, but the alert row shows only the last decision and a true positive can be flipped by the same officer. Fix: refuse a second disposition, or require MLRO and a reason to reopen.
- **KY3 (true_positive needs no note; FP note is a length check) → CONFIRMED, Low.** Code: note is checked only for `false_positive`, length only. Same as PO/F-family notes.
- **KY4 (no escalate/STR link from a KYT alert) → PLAUSIBLE, Low-Medium.** Only `true_positive`/`false_positive` are accepted (`manager.py:1156-1158`); I grepped for transaction-alert links in `reporting/goaml.py` and found none, but did not trace the report-creation UI. Not verified end to end.
- **KY6 → agree REFUTED.**
- **Code-reviewer, QA, compliance:** no change, no findings.

## What the team missed
Nothing new. Note KY2 and compliance F-1 share the missing "disposition only from open" guard; fixing both in one pass is cheaper.

## Open (unchanged otherwise)
High: DB1/CS-28. Medium-High: FZ1, NT1. Medium: FG3, CS-27 look-back, SS2, DS1/FG1, RS1, RX1, ED3 (+ED1/ED2), SO1, RL1, MA1/LM1, RP1, SS5, CR1, TD1, TX1, CL1, N3c, QU1, PC1b, CS-13, CS-14, 3.1, RT1. Medium-Low or Low-Medium: KY2, KY4, KY1 (policy), SC1, RA1, delisting cascade, RX2, CH1, VE1, CAL1-3, FZ2, FG2a, AI1, AI2, LV1. Low: KY3, RA2, PO1, PO6, BO1, ED4, ED5, CO2, CAL4, FZ3, AI3, AI4, LV2.

## BLOCKED / not checked
- No re-run of the red-team or mlro-user drivers; verified by reading master only.
- mlro-user's log for the transactions behind KY5 not read; the web KYT alert page; STR creation path (KY4); global staleness banner (SC1).
- Legal view of KYT review requirements (no corpus). Full suite not run (`test_entrypoint.py` fails under an `rm` shim).

## Files and commit
`reports/daily/2026-12-16/skeptic.md`, branch `routine/2026-12-16-skeptic`; SHA in the final reply.

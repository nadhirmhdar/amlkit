# Lead consolidated report: 2026-12-20

## 1. Headline: RED (carried). FZ1 still the open HIGH item. New today: every rescreen ignores the org alert threshold (L-231/TH7, MEDIUM, CONFIRMED by a new lead repro). A firm that sets a stricter threshold is not monitored at it. This also refutes the skeptic's claim that TH1 weakens the whole-book rescreen, and caps mlro-user's TH4 gap at the next refresh.
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975` (`git ls-remote`, 2026-12-20), unchanged for 27 days; newest PR #468 (merged 2026-11-23). Draft #411 (docs only) updated 2026-12-20 00:47 UTC, not reviewed. All six role branches were there on the first fetch. Not a no-change run: mlro-user (TH4 runtime) and red-team (purge guard) both report new material.

## 2. Per role
| Role | Job | One-line result | Evidence quality | My confidence |
|---|---|---|---|---|
| code-reviewer | done (no-change shortcut) | GREEN; CR set carried | `ls-remote`, PR refs | High |
| qa-regression | done (no-change shortcut) | GREEN; 11-24 baseline (3023 passed, 2 skipped) still applies | `ls-remote` | High |
| red-team | done (read only, no probe) | FG4 leaves the freeze and report purge guards intact; the open-alert guard is weakened (low) | file read; lead re-read `manager.py:854-881` | High |
| compliance-specialist | done (no-change shortcut) | AMBER unchanged; CS-27 look-back still unconfirmed | `ls-remote`, `gh api` | High |
| mlro-user | done (web driver `thr20`) | TH4 runtime: a customer cleared at 1.0 stays cleared after reset until a rescreen; TH1 and TH2 reconfirmed on web; TH6 refuted | JSON step log | High on facts. "High" severity is over-rated (see 3) |
| skeptic | done (source read, no run) | TH4 Medium; purge guard Low; "TH1 weakens the post-refresh rescreen" | file:line | Medium: **one material error**. Rescreen does not use the org threshold (see L-231) |

## 3. Consolidated findings
| id | Sev (lead) | Raised by | Skeptic | Lead verdict | Action |
|---|---|---|---|---|---|
| L-202 FZ1: an escalated sanctions alert creates no freeze obligation | **HIGH** | (carried) | Med-High | CONFIRMED; repro exits 0 today | HELD `2026-12-11-lead-fz1-escalated-freeze.md`; **Nadhir** |
| **L-231 TH7 (new, lead)**: `rescreen_all` runs at 0.85 whatever the org threshold is | **MEDIUM** | lead (found while checking the skeptic) | n/a (the skeptic said the opposite) | **CONFIRMED**. `engine.py:542` defaults to `DEFAULT_THRESHOLD`; its callers `scheduler.py:132,226` and `screening.py:287` pass no threshold. Repro: org at 0.75, a new listing scores 0.80 against an existing customer, the rescreen records `threshold=0.85` and raises 0 alerts; control at 0.75 raises 1 | HELD `scripts/proposals/2026-12-20-lead-rescreen-org-threshold.md` (rescreen at min(org, 0.85)); **Nadhir** |
| L-230 TH4: changing the threshold triggers no rescreen | **LOW-MEDIUM** | mlro-user (High), skeptic (Med) | CONFIRMED Medium | **CONFIRMED** at runtime (mlro-user log + lead repro part B). Rated down because rescreens ignore the org threshold: the next refresh, or "Re-screen now", catches the customer **even while the org is still at 1.0**. The gap lasts until the next refresh, whose production cadence is unknown | Same 12-19 proposal (TH4 section) |
| L-227 TH1: threshold accepted up to 1.0 | **MEDIUM** (kept) | mlro-user (High) | Medium | CONFIRMED again on web. Its reach is narrower than the skeptic says: onboarding, ad-hoc and UBO screening only, not list-update rescreens | HELD `2026-12-19-lead-threshold-governance.md` |
| L-228 TH2: reset to default writes no audit row | **MEDIUM** (kept) | mlro-user, skeptic | Medium | CONFIRMED on web (`admin.py:325-327` returns before `audit()`) | Same proposal |
| L-232 PG1 (new): FG4 cascade removes the open-alert purge blocker | **LOW** | red-team, skeptic | CONFIRMED Low | CONFIRMED by reading `manager.py:872-879` (alerts JOIN screenings). Freeze and report guards are unaffected (REFUTED as affected). Needs purge switched on (off by default) | Folds into L-210 FG4 (a snapshot-and-keep fix also fixes this) |
| TH6 | none | mlro-user | refuted | REFUTED | Closed |
| L-229 TH3, L-210 FG4, L-224–226 SG1–4, L-220–223, L-215, L-216–219, L-205, L-180, L-213/214, L-211/212, F-1, AI1/2, NT1, RX1, ED3/5, CAL, PO1/6, CH1, CO2, BO1, UL1, VE1, RT4, F2, ST1, FG2, L-163 CS-27, DB1/CS-28, rest | as on 12-19 | (carried) | as before | CONFIRMED; all 26 earlier `repro_lead/` scripts exit 0 today | HELD / carried |

FIXED on master since the last report: none (master unchanged).

**Adjudication**
- **The skeptic's "what the team missed" is REFUTED.** The skeptic said a weakened threshold also weakens the post-refresh rescreen. It does not: all three `rescreen_all` callers omit `threshold`, and the repro shows an org at 1.0 still alerted by the rescreen. The real defect runs the other way: a *stricter* org setting is silently not applied to ongoing monitoring (L-231).
- **TH4 is LOW-MEDIUM, not High (mlro-user) or Medium (skeptic).** The exposure is bounded by the refresh cadence, and the MLRO already has a working "Re-screen now". The banner or auto-rescreen is still worth doing.
- **Fix order matters.** L-231's naive fix (pass the org threshold) would make TH1 hit the whole book. So either use `min(org, default)` as proposed, or land the TH1 ceiling first.

## 4. Combined assessment
1. Tier 1 unchanged: FZ1 and the CS-27 look-back. Master has been frozen 27 days; 26 lead proposal files are unlanded.
2. The threshold cluster is now one design decision: TH1 ceiling + TH2 audit + L-231 rescreen threshold + TH4 banner (+ the NT1 review band).
3. Next is the freshness cluster (DS1, ST1, SC1, RS1, L-205, FG4 + PG1, SS2).
4. A cheap audit bundle with no behaviour risk: DC1 + SG2 A/B + TH2.
5. Evidence quality is good. The skeptic's read-only verdict was wrong on one point, caught by a runtime repro.

## 5. Corrections I made
Branch `routine/2026-12-20-lead`, built on `routine/2026-12-19-lead`. New files only; `amlkit/` untouched (`git diff origin/master HEAD -- amlkit` is empty). No production, no `/system/*`, no secrets, synthetic data only. Scratch venv from `requirements.txt` + `requirements-dev.txt`. OCR is not relevant (passporteye not installed).
- Owed from 12-19: none.
- New `repro_lead/th7_rescreen_ignores_org_threshold_2026_12_20.py`, exit 0:
  ```
  A screenings.threshold recorded for the list_update rescreen=0.85
  A org_threshold=0.75 score=0.800 alerts_at_onboard=0 rescreen={'screened': 1, 'alerts': 0, 'unscreenable': 0} alerts_after_rescreen=0
  A control rescreen_all(threshold=0.75) -> {'screened': 1, 'alerts': 1, 'unscreenable': 0} alerts=1
  B org_threshold=1.0 score=0.900 alerts_at_onboard=0 rescreen={'screened': 1, 'alerts': 1, 'unscreenable': 0} alerts_after_rescreen=1
  A_stricter_threshold_ignored=True B_weaker_threshold_ignored=True
  ```
  (Setup note: the repro calls `match.cache.invalidate()` after the list update, as `scheduler.py:123` does. Without that call, candidate lookup returns 0 and the control gives a false negative.)
- New HELD `scripts/proposals/2026-12-20-lead-rescreen-org-threshold.md` (diff in `rescreen_all`, 4 tests, ordering against TH1).
- Re-runs on `f3c8227` (`reports/daily/2026-12-20/evidence/lead_on_f3c8227.txt`): `exit0_count=27 of 27`.
- Commit SHA: in the final reply.

## 6. Decisions needed from Nadhir
1. **FZ1 (urgent, carried):** choose option 1 or 2; run a read-only production check for escalated UN/EOCN alerts.
2. **CS-27 look-back (carried):** confirm that a refresh + `rescreen_all` ran after 2026-11-18 14:36 UTC.
3. **Threshold cluster (extended):** (a) ceiling 0.90 vs confirm + banner (TH1); (b) approve the TH2 audit diff; (c) **new:** should rescreens use min(org, 0.85) (recommended) or exactly the org value (only after the ceiling)? (d) Owner-only read-only checks: is any production org's threshold set below 0.85 (affected by L-231) or above 0.90 (TH1)? And what is the Cloud Scheduler refresh cadence (bounds TH4)?
4. **Freshness cluster (carried):** DS1 + L-205 + L-210/PG1 + SC1 + RS1.
5. **Record integrity (carried):** DC1 diff; SG2 A/B; SG1 field choice; DC2/DC4.
6. **Disposition / KYT (carried):** F-1 + KY2/KY3; KY1; KY4.
7. **Operator lifecycle (carried):** RA1 option A + LV1/LV2 + TH3.

## 7. Next run: carried over
- **Owed by the lead:** none. If master moves, rebuild the venv and re-run all 27 `repro_lead/` scripts (`PYTHONPATH=.`, `PATH=/usr/local/bin:/usr/bin:/bin`).
- **Untested:** runtime purge with FG4 (PG1); web threshold banner; SG5 notes tab; `documents` UPDATE paths; client IP behind a proxy; SC1 on periodic review; web KYT alert page; KYT→STR end to end; MLRO reactivation MFA; the freeze page after delisting; production alert loss from delisting; real EOCN/UN partial parses; Gemini output; escalated UN/EOCN alerts in production; GCS documents; production refresh cadence.
- **Landing order:** 1 FZ1 + CS-27; 2 freshness cluster (incl. FG4/PG1); 3 disposition integrity; 4 audit bundle (DC1 + SG2 A/B + TH2); 5 threshold cluster (TH1 ceiling → L-231 → TH4 banner; NT1 band); 6 Option B floor; 7 AI audit row and switch; 8 RX1; 9 ED3 with F-2; 10 operator lifecycle (RA1 + TH3).

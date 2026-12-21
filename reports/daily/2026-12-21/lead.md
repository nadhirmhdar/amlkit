# Lead consolidated report: 2026-12-21

## 1. Headline: RED (carried). FZ1 is still the open HIGH item.
New today: one officer can lower a customer from high risk, and can override the FATF country tier derived from nationality, with no MLRO involved (RK1/RK2, MEDIUM, CONFIRMED by a new lead repro). The red-team purge-guard bypass (PG1) is now proven at runtime.
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975` (`git ls-remote`, 2026-12-21), unchanged for 28 days; the newest PR is still #468. All six role branches were there on the first fetch. This is not a no-change run: mlro-user (RK1–RK5) and red-team (runtime PG1) both report new material.

## 2. Per role
| Role | Job | One-line result | Evidence quality | My confidence |
|---|---|---|---|---|
| code-reviewer | done (no-change shortcut) | GREEN; CR set carried | `ls-remote`, PR refs | High |
| qa-regression | done (no-change shortcut) | GREEN; the 11-24 baseline (3023 passed, 2 skipped) still applies | `ls-remote` | High |
| red-team | done (runtime probe, scratch DB) | PG1 proven: a refresh that drops the entity cascades the alert away, and the customer becomes purgeable | Probe and evidence file; **the lead re-ran it: same output, exit 0** | High |
| compliance-specialist | done (no-change shortcut) | AMBER unchanged; the CS-27 look-back is still unconfirmed | `ls-remote`, `gh api` | High |
| mlro-user | done (mobile driver `dng21`) | RK1/RK2 rated High; RK3 Low; RK4 plausible; RK5 refuted | JSON step log | High on the facts. "High" severity is over-rated (see 3) |
| skeptic | done (source read, no run) | RK1/RK2 Medium; RK4 refuted; "next review 3 years out is probably wrong" | file:line | Medium-High. Right that a factor edit carries `next_review` forward. Missed that the next periodic review then applies the 36-month interval (mlro-user's log shows `2029-12-05`) |

## 3. Consolidated findings
| id | Sev (lead) | Raised by | Skeptic | Lead verdict | Action |
|---|---|---|---|---|---|
| L-202 FZ1: an escalated sanctions alert creates no freeze obligation | **HIGH** | (carried) | Med-High | CONFIRMED; the repro exits 0 today | HELD `2026-12-11-lead-fz1-escalated-freeze.md`; **Nadhir** |
| **L-233 RK1 (new)**: an officer lowers high to low alone; the only control is a 10-character reason, checked by length | **MEDIUM** | mlro-user (High) | Medium | **CONFIRMED**. `mobile.py:882-980` has no `require_role`, and the check is `len(reason) < MIN_DOWNGRADE_REASON` (:930). The downgrade is audited with old, new and the reason. Lead repro part 1 | HELD `scripts/proposals/2026-12-21-lead-risk-downgrade-governance.md` (part 2); **Nadhir** (policy) |
| **L-234 RK2 (new)**: a factor edit overrides the FATF tier derived from nationality | **MEDIUM** (above RK1 within the band) | mlro-user (High) | Medium | **CONFIRMED** at runtime. In the repro, an IR national onboards at `fatf_blacklist` (85, high); `reassess_risk(jurisdiction_tier="standard")` then gives 25, medium, and **`requires_edd` False**. `manager.py:2034` takes the override first, and nothing re-derives the tier (onboarding does, at :499). For a PEP, EDD stays on through the `pep` trigger (mlro-user's log matches this) | Same proposal, part 1 (the derived tier becomes a floor). Recommended whatever the policy choice |
| L-235 RK3: a periodic review with `no_change` silently ignores `new_risk_rating` | LOW | mlro-user, skeptic | Low | CONFIRMED from mlro-user's log (200, rating stays low). Code not re-read | Carried; fold into the RK proposal tests |
| RK4: PEP next review at 12 months, not 24 | none | mlro-user | refuted | REFUTED. The date comes from the onboarding rating and is carried forward. The repro shows `next_review` unchanged across the factor edit | Closed |
| RK5 | none | mlro-user | refuted | REFUTED | Closed |
| L-232 PG1: FG4 cascade removes the open-alert purge blocker | **LOW-MEDIUM** (raised from Low) | red-team, skeptic | Low-Medium | **CONFIRMED at runtime** (lead re-run: `purged(dry)=0 skipped=[(1,['open_alert'])]` → `purged(dry)=1 skipped=[]`). Still needs purge switched on (off by default) | Folds into L-210 FG4 |
| L-231 TH7, L-230 TH4, L-227 TH1, L-228 TH2, L-229 TH3, L-210 FG4, L-224–226 SG1–4, L-220–223, L-215, L-216–219, L-205, L-180, L-213/214, L-211/212, F-1, AI1/2, NT1, RX1, ED3/5, CAL, PO1/6, CH1, CO2, BO1, UL1, VE1, RT4, F2, ST1, FG2, L-163 CS-27, DB1/CS-28, rest | as on 12-20 | (carried) | as before | CONFIRMED; all 27 earlier `repro_lead/` scripts exit 0 today | HELD / carried |

FIXED on master since the last report: none (master unchanged).

**Adjudication**
- **RK1/RK2 are MEDIUM, not High.** The control that exists (reason plus an audit row with old, new and `downgrade: true`) means a supervisor can detect the change after the fact. PEP status keeps EDD on whatever the band. RK2 ranks above RK1 because it is a data-integrity defect, not a policy choice: a non-PEP blacklist national loses EDD entirely.
- **The skeptic is half right on "3 years".** The factor edit carries `next_review` forward (repro: `2027-12-16` both before and after). But the next periodic review, which an officer can also complete, recomputes from the lowered rating: mlro-user's log shows `next_review: 2029-12-05` after review. So the downgrade does stretch the cycle, one review later.
- **The skeptic's shared "control-weakening needs an MLRO" pattern (TH1, RK1, RK2, TH3/RA1) is endorsed as a design direction.** Part 1 of the RK proposal stands alone and should not wait for that design.
- Web: no web route edits risk factors after onboarding (`jurisdiction_tier` appears only in the onboarding form, `customers.py:112`), so RK1/RK2 are mobile only.

## 4. Combined assessment
1. Tier 1 unchanged: FZ1 and the CS-27 look-back. Master has been frozen 28 days; 27 lead proposal files are unlanded.
2. A third governance cluster is emerging: one person can weaken a control (TH1 threshold, RK1 downgrade, RK2 tier override, TH3/RA1). One MLRO-approval guard would cover all of them.
3. RK2 part 1 (the derived tier as a floor) is small, has no policy dependency, and closes an EDD bypass. It is a good candidate to land early.
4. FG4 now has four proven consequences (alert loss, delisting, freeze view, purge guard). One snapshot-and-keep fix covers all four.
5. Evidence quality is good. Both new claims reproduced at runtime by the lead.

## 5. Corrections I made
Branch `routine/2026-12-21-lead`, built on `routine/2026-12-20-lead`. New files only; `amlkit/` untouched (`git diff origin/master HEAD -- amlkit` is empty). No production, no `/system/*`, no secrets, synthetic data only. Scratch venv from `requirements.txt` + `requirements-dev.txt`. OCR is not relevant (passporteye not installed).
- Owed from 12-20: none.
- New `repro_lead/rk1_rk2_officer_risk_downgrade_2026_12_21.py`, exit 0:
  ```
  P1 route_has_role_gate=False reason_check_is_length_only=True MIN_DOWNGRADE_REASON=10
  P2 fatf_countries IR=blacklist
  P2 after onboarding (caller passed tier=standard): rating=high score=85.0 tier=fatf_blacklist next_review=2027-12-16
  P2 after reassess_risk(jurisdiction_tier='standard'): rating=medium score=25.0 tier=standard next_review=2027-12-16 requires_edd=False
  P2 nationality-derived tier overridden=True; next_review carried forward=True
  RK1_no_role_gate=True RK2_tier_override=True
  ```
- New HELD proposal `scripts/proposals/2026-12-21-lead-risk-downgrade-governance.md`: part 1 makes the derived tier a floor; part 2 makes a downgrade from high MLRO-only (option B is a four-eyes approval); 4 tests.
- Re-ran red-team's `repro_redteam/probe_purge_guard.py` from their branch (scratch copy, not committed): same output, exit 0.
- Re-runs on `f3c8227` (`reports/daily/2026-12-21/evidence/lead_on_f3c8227.txt`): `exit0_count=28 of 28`.
- Commit SHA: in the final reply.

## 6. Decisions needed from Nadhir
1. **FZ1 (urgent, carried):** choose option 1 or 2; run a read-only production check for escalated UN/EOCN alerts.
2. **CS-27 look-back (carried):** confirm that a refresh + `rescreen_all` ran after 2026-11-18 14:36 UTC.
3. **New, risk governance:** (a) approve RK2 part 1 (the derived tier as a floor; recommended now); (b) policy: should a downgrade from high need an MLRO (part 2), a second-MLRO approval (option B), or is reason-plus-audit accepted?
4. **Threshold cluster (carried):** TH1 ceiling; TH2 audit diff; L-231 min(org, 0.85); owner-only read-only checks of production thresholds and the refresh cadence.
5. **Freshness cluster (carried):** DS1 + L-205 + L-210/PG1 + SC1 + RS1.
6. **Record integrity (carried):** DC1 diff; SG2 A/B; SG1 field choice; DC2/DC4.
7. **Disposition / KYT (carried):** F-1 + KY2/KY3; KY1; KY4.
8. **Operator lifecycle (carried):** RA1 option A + LV1/LV2 + TH3.

## 7. Next run: carried over
- **Owed by the lead:** none. If master moves, rebuild the venv and re-run all 28 `repro_lead/` scripts (`PYTHONPATH=.`, `PATH=/usr/local/bin:/usr/bin:/bin`).
- **Untested:** whether a risk downgrade appears on any MLRO queue or in the web UI; RK3 in code; the real (non-dry) purge path; web threshold banner; SG5 notes tab; `documents` UPDATE paths; client IP behind a proxy; SC1 on periodic review; web KYT alert page; KYT→STR end to end; MLRO reactivation MFA; the freeze page after delisting; real EOCN/UN partial parses; Gemini output; escalated UN/EOCN alerts in production; GCS documents; production refresh cadence.
- **Landing order:** 1 FZ1 + CS-27; 2 freshness cluster (incl. FG4/PG1); 3 RK2 part 1 (small, no policy dependency); 4 disposition integrity; 5 audit bundle (DC1 + SG2 A/B + TH2); 6 governance cluster (TH1 ceiling → L-231 → TH4 banner; RK1 part 2; NT1 band); 7 Option B floor; 8 AI audit row and switch; 9 RX1; 10 ED3 with F-2; 11 operator lifecycle (RA1 + TH3).

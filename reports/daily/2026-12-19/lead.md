# Lead consolidated report: 2026-12-19

## 1. Headline: RED (carried). FZ1 is still the open HIGH item. New today: an MLRO can raise the alert threshold to 1.0 (silently dropping near-miss names) and resetting it leaves no audit trail (TH1/TH2, both MEDIUM, CONFIRMED by a new lead repro).
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975` (`git ls-remote`, 2026-12-19), unchanged for 26 days; newest PR #468 (merged 2026-11-23). Draft #411 (docs only) updated 2026-12-19 00:47 UTC, not reviewed. All six role branches present on first fetch. Not a no-change run: mlro-user raised TH1–TH4.

## 2. Per role
| Role | Job | One-line result | Evidence quality | My confidence |
|---|---|---|---|---|
| code-reviewer | done (no-change shortcut) | GREEN; CR set carried | `ls-remote`, PR refs | High |
| qa-regression | done (no-change shortcut) | GREEN; 11-24 baseline (3023 passed, 2 skipped) still applies | `ls-remote`, `gh api` | High |
| red-team | done (`probe_cascade_run.py`) | FG4 cascade proven at runtime: decided alert + review deleted, report orphaned | runtime output; **lead re-ran it, same numbers** | High; **not new** (= L-210, lead-proven 12-14) |
| compliance-specialist | done (no-change shortcut) | AMBER unchanged; CS-27 look-back unconfirmed | `ls-remote`, `gh api` | High |
| mlro-user | done (driver `thr19`, mobile admin API) | TH1 high, TH2/TH3 medium, TH4 low, TH5 refuted | JSON step log | High on facts; TH1 over-rated (4th run running) |
| skeptic | done (source read, no run) | FG4 Medium; TH1 Medium; TH2 Medium; TH3 L-M; TH4 PLAUSIBLE L-M | file:line | High; matches my runtime check, one correction (see 3) |

## 3. Consolidated findings
| id | Sev (lead) | Raised by | Skeptic | Lead verdict | Action |
|---|---|---|---|---|---|
| L-202 FZ1: escalated sanctions alert creates no freeze obligation | **HIGH** | (carried) | Med-High | CONFIRMED; repro exits 0 today | HELD `2026-12-11-lead-fz1-escalated-freeze.md`; **Nadhir** |
| **L-227 TH1 (new)**: threshold accepted up to 1.0; near-miss variant cleared with no warning | **MEDIUM** | mlro-user (High) | CONFIRMED Medium | **CONFIRMED** (lead repro: "Mohammed Ali Al-Rashid" vs "Mohammed Ali Hassan Al-Rashid" scores **0.900**: hit at 0.85, dropped at 1.0). Range check `admin.py:331`, `mobile.py:1574`; hard cut `engine.py:315`. **Correction to skeptic:** a 0.95 ceiling would not catch this variant; ceiling must be ≤ 0.90 or come with a banner/review band | HELD `scripts/proposals/2026-12-19-lead-threshold-governance.md`; **Nadhir** (ceiling value) |
| **L-228 TH2 (new)**: reset-to-default writes no audit row; set row has no previous value | **MEDIUM** | mlro-user, skeptic | CONFIRMED Medium | **CONFIRMED** (repro source check; `admin.py:325-327` and `mobile.py:1571-1573` return before `audit()`; detail `{"threshold": value}` only) | HELD same proposal (cheap; no behaviour risk) |
| L-229 TH3 (new): MLRO sets colleague's password directly, no forced change, audit detail empty | LOW-MEDIUM | mlro-user (Med) | L-M | CONFIRMED (`admin.py:396-399`, `mobile.py:1606`; no must-change column in `db.py`). Same family as RA1 | Merge into RA1; same proposal, TH3 section |
| L-230 TH4 (new): threshold change triggers no rescreen; old alerts not marked | LOW | mlro-user (Low) | PLAUSIBLE L-M | CONFIRMED for "no rescreen" (grep: `set_org_alert_threshold` only called by the two routes); runtime effect untested | Same proposal, TH4 section |
| TH5 | none | mlro-user | refuted | REFUTED (officer 403, range check, tenant scope, token revoked) | Closed |
| L-210 delisting cascade (FG4) | **MEDIUM** (kept) | red-team, skeptic, lead | CONFIRMED Medium | Duplicate; re-run today: `alerts 1→0, alert_reviews 1→0, report.alert_id 1→None`. Freeze case already covered by lead `fg3_refresh_cascades_alert_records_2026_12_14.py` (exit 0 today) | HELD `2026-12-14-lead-delist-keeps-alert-records.md` + `2026-12-12-freshness-gate.md` |
| L-224 SG2, L-225 SG1, L-226 SG3/SG4 | as 12-18 | (carried) | as before | CONFIRMED; SG2 repro exit 0 | HELD `2026-12-18-lead-signature-note-integrity.md` |
| L-220–L-223 DC1–DC6, RS1, L-215 SC1, L-216–L-219 KY1–4, L-205, L-180 DS1/FG1, L-213/214 RA1/RA2, L-211/212 LV1/LV2, F-1, AI1/AI2, NT1, RX1, ED3/ED5, CAL, PO1/PO6, CH1, CO2, BO1, UL1, VE1, RT4, F2, ST1, FG2 | as 12-18 | (carried) | as before | CONFIRMED; all 26 `repro_lead/` scripts exit 0 today | HELD / carried |
| L-163 CS-27 look-back, DB1/CS-28, L-166, L-170, L-181 SS2, L-203/204 FZ2/FZ3, MB1 residual, rest | as 12-18 | | | unchanged (master unchanged) | carried |

FIXED on master since last report: none.

**Adjudication**
- **TH1 MEDIUM, not HIGH.** Only the accountable MLRO can set it, the range is stated on `/admin`, and it is reversible. What makes it real: >0.90 effectively disables fuzzy matching, there is no banner on screening pages and `low_confidence` ignores it. Combined with TH2 the change can be made and undone leaving one row with no "from".
- **TH2 MEDIUM.** It is the cheaper and sharper half: a screening-sensitivity control with an incomplete audit trail is the thing a supervisor would ask about. Fix is ~6 lines.
- **TH3 folds into RA1** (one credential-lifecycle fix: reset link or must-change flag).
- **NT1 link (skeptic's "missed" note, agreed):** TH1 and NT1 share the hard `score >= threshold` cut; a review band is the single structural fix for both. Recorded as proposal option B.

## 4. Combined assessment
1. Tier 1 unchanged: FZ1 and CS-27 look-back. Master frozen 26 days; 25 lead proposal files now unlanded.
2. Freshness cluster next (DS1, ST1, SC1, RS1, L-205, L-210/FG4, SS2); FG4 now has runtime proof from two roles.
3. Cheap audit bundle with no behaviour risk: DC1 + SG2 A/B + **TH2**.
4. Screening sensitivity: TH1 ceiling + NT1 review band, one design decision.
5. Evidence quality is good; every new claim re-run by the lead today.

## 5. Corrections I made
Branch `routine/2026-12-19-lead`, built on `routine/2026-12-18-lead`. New files only; `amlkit/` untouched (`git diff origin/master HEAD -- amlkit` empty). No production, no `/system/*`, no secrets, synthetic data. Scratch venv from `requirements.txt` + `requirements-dev.txt`; OCR not relevant, passporteye not installed.
- Owed from 12-18: none.
- New `repro_lead/th1_th2_threshold_ceiling_and_audit_2026_12_19.py`, exit 0:
  ```
  score=0.900 default=0.85 hit_at_default=True min_allowed=0.5 hit_at_1.0=False
  web_reset_audited=False mobile_reset_audited=False previous_value_in_audit_detail=False
  TH1_reproduced=True TH2_reproduced=True
  ```
- New HELD `scripts/proposals/2026-12-19-lead-threshold-governance.md` (option A: 0.90 ceiling + reset audit + `previous`; option B: confirm/banner/review band; TH4 rescreen offer; TH3 reset link/must-change; tests).
- Re-runs on `f3c8227` (`reports/daily/2026-12-19/evidence/lead_on_f3c8227.txt`): `exit0_count=26 of 26`; red-team `probe_cascade_run.py` re-run, identical before/after counts.
- Commit SHA: in the final reply.

## 6. Decisions needed from Nadhir
1. **FZ1 (urgent, carried):** option 1 or 2; read-only production check for escalated UN/EOCN alerts.
2. **CS-27 look-back (carried):** confirm a refresh + `rescreen_all` ran after 2026-11-18 14:36 UTC.
3. **Threshold governance (new):** ceiling (0.90 suggested) vs. confirm+banner; approve the TH2 audit diff. Also: is any production org currently above 0.90? (read-only check, owner only).
4. **Freshness cluster (carried):** DS1 + L-205 + L-210 + SC1 + RS1.
5. **Record integrity (carried):** DC1 diff; SG2 A/B; SG1 field choice; DC2/DC4.
6. **Disposition / KYT (carried):** F-1 + KY2/KY3; KY1; KY4.
7. **Operator lifecycle (carried):** RA1 option A + LV1/LV2 + TH3.

## 7. Next run: carried over
- **Owed by the lead:** none. If master moves, rebuild venv and re-run all 26 `repro_lead/` scripts (`PYTHONPATH=.`, `PATH=/usr/local/bin:/usr/bin:/bin`).
- **Untested:** TH4 runtime (rescreen after threshold decrease); web threshold banner; SG5 notes tab; `documents` UPDATE paths; client IP behind proxy; SC1 on periodic review; web KYT alert page; KYT→STR end to end; MLRO reactivation MFA; freeze page after delisting; production alert loss from delisting; real EOCN/UN partial parses; Gemini output; escalated UN/EOCN alerts in production; GCS documents.
- **Landing order:** 1 FZ1 + CS-27; 2 freshness cluster; 3 disposition integrity; 4 audit bundle (DC1 + SG2 A/B + TH2); 5 TH1/NT1 screening sensitivity; 6 Option B floor; 7 AI audit row and switch; 8 RX1; 9 ED3 with F-2; 10 operator lifecycle (RA1 + TH3).

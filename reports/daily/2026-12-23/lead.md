# Lead consolidated report: 2026-12-23

## 1. Headline: RED (carried). FZ1 is still the open HIGH item.
New today: the session "idle timeout" is never refreshed, so every web and mobile session ends 8 h after sign-in, active or not (IDLE1). The lead CONFIRMED it at runtime and rates it LOW-MEDIUM, a usability/documentation defect, not a security one. The mobile MFA sign-in checks came back clean.
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975` (`git ls-remote`, 2026-12-23), unchanged for 30 days; newest PR still #468. All six role branches were present on the first fetch. This is not a no-change run, because mlro-user (MB3–MB8) and skeptic (IDLE1) report new material.

## 2. Per role
| Role | Job | One-line result | Evidence quality | My confidence |
|---|---|---|---|---|
| code-reviewer | done (no-change shortcut) | GREEN; CR set carried | `ls-remote`, PR refs | High |
| qa-regression | done (no-change shortcut) | GREEN; 11-24 baseline (3023 passed, 2 skipped) stands | `ls-remote` | High |
| red-team | done (consolidation, no probe) | AMBER; table of 10 open items, none fixed | per-item probe names, held-fix files | High. Its severities for FG3/FG5 are below mine (see 3) |
| compliance-specialist | done (no-change shortcut) | AMBER unchanged; CS-27 look-back still unconfirmed; draft #411 updated (docs only, not reviewed) | `ls-remote`, `git log`, `gh api` | High |
| mlro-user | done (driver `mob23`) | GREEN; MB3/MB4/MB5 REFUTED (MFA lock, no enumeration, per-token logout); MB6/MB7/MB8 Low | step table, `mlro-user-evidence/log_mob23.json` | High on the clean results; MB6's 14-day premise is wrong in practice (IDLE1) |
| skeptic | done (source read) | IDLE1 found; MB6 partly refuted; agrees red-team facts, FG3/FG5 Medium | file:line (`auth.py:380-385`, `:395-401`) + grep; not run | High. Lead confirmed it at runtime |

## 3. Consolidated findings
| id | Sev (lead) | Raised by | Skeptic | Lead verdict | Action |
|---|---|---|---|---|---|
| L-202 FZ1: escalated sanctions alert creates no freeze obligation | **HIGH** | (carried) | Med-High | CONFIRMED; repro exits 0 today | HELD `2026-12-11-lead-fz1-escalated-freeze.md`; **Nadhir** |
| **L-240 IDLE1 (new)**: `last_active` never refreshed; `update_session_activity` has no caller; effective session = absolute 8 h, 14-day `SESSION_LIFETIME` unreachable | **LOW-MEDIUM** | skeptic | Low-Medium | **CONFIRMED at runtime**: 5 requests → 200, `last_active` unchanged; 10 min later → 401 (`auth.py:380-401`, callers via `deps.py:117`, `mobile.py:104/242`) | HELD `scripts/proposals/2026-12-23-lead-idle1-last-active.md`; **Nadhir** (option A real idle / B absolute 8 h) |
| L-241 MB6: mobile MLRO token valid 14 days | LOW | mlro-user | Partly refuted | PARTLY REFUTED today (8 h in practice, per IDLE1). Becomes real if IDLE1 option A lands, so decide together | Folded into L-240 |
| L-242 MB7: 5 wrong TOTP codes lock the MLRO 15 min (attacker with password can force it) | LOW | mlro-user | Confirmed, Low | CONFIRMED (mlro-user log; `auth.py:947-948`, `:1074-1075` per skeptic). Accepted trade-off | No action |
| L-243 MB8: MFA lockout notifies nobody, audit row only | LOW | mlro-user | Confirmed, Low | CONFIRMED (same evidence) | Carried; optional email to other MLRO alongside the lockout |
| MB3/MB4/MB5 | none | mlro-user | Refuted | REFUTED as defects (log `log_mob23.json`) | Closed |
| L-236 FG5, L-210 FG4, L-205 FG3, DS1/FG1, L-232 PG1, SC1/RS1 | MEDIUM (FG3/FG4/FG5); as before for rest | red-team, skeptic | Medium | CONFIRMED; repros exit 0 | HELD freshness-gate proposal (red-team) + lead files; one `load()` change |
| L-233 RK1, L-234 RK2 | MEDIUM | (carried; mlro-user lists High) | Medium | CONFIRMED; repro exits 0 | HELD `2026-12-21-lead-risk-downgrade-governance.md` |
| PC1/PC1b, BO1, VE1, TK1(=UL1), PW1 | as red-team (low to low-medium) | red-team | agree | CONFIRMED (earlier probes; BO1/VE1/UL1 lead repros exit 0) | HELD as listed by red-team |
| All other carried items (TH1–TH7, SG1–SG5, DC1–DC6, KY1–KY4, F-1, AI1/2, NT1, RX1, ED3/5, CAL, PO1/6, CH1, CO2, RT4, F2, ST1, FG2, L-163 CS-27, DB1/CS-28, CSV2–CSV4, ...) | as on 12-22 | (carried) | as before | CONFIRMED where a lead repro exists (all exit 0) | HELD / carried |

FIXED on master since the last report: none (master unchanged).

**Adjudication**
- **IDLE1 is LOW-MEDIUM, matching the skeptic.** It fails safe (shorter, not longer), but users are signed out mid-task at hour 8, and the code comment plus the 2026-09-21 security review claim an idle+absolute model that does not exist. The test `tests/test_idle_timeout.py` backdates rows by hand and never exercises a request refreshing them, which is why it passed.
- **Red-team vs skeptic on FG3/FG5:** I keep MEDIUM for both (12-14 and 12-22 reasoning: alert and four-eyes records are deleted and nothing records it). Red-team's suggested order matches the lead landing order.
- **mlro-user "High" list (RK1, RK2, TH1, TH4, NT1):** standing role ratings; earlier lead adjudications stand.

## 4. Combined assessment
1. Tier 1 unchanged: FZ1 and the CS-27 look-back. Master frozen 30 days; 29 lead proposal files unlanded.
2. Authentication is solid on mobile: MFA gating, lockout, no enumeration, per-token logout all hold.
3. IDLE1 is another "documented control vs runtime behaviour" gap; cheap to fix either way once Nadhir picks the policy.
4. Freshness cluster (FG1/FG3/FG4/FG5/PG1) remains the largest structural risk after FZ1.
5. Evidence quality good: the one new defect claim was reproduced by the lead; 30 of 30 lead repros exit 0.

## 5. Corrections I made
Branch `routine/2026-12-23-lead`, built on `routine/2026-12-22-lead`. New files only; `amlkit/` untouched (`git diff --quiet origin/master HEAD -- amlkit` empty). No production, no `/system/*`, no secrets, synthetic data only. Scratch venv from `requirements.txt` + `requirements-dev.txt`; no OCR involved.
- Owed from 12-22: none.
- New `repro_lead/idle1_last_active_never_refreshed_2026_12_23.py`, exit 0:
  ```
  5 authenticated requests: [200, 200, 200, 200, 200]
  last_active before=2026-12-22T19:40:35+00:00 after=2026-12-22T19:40:35+00:00 refreshed_by_requests=False
  request 10 minutes after the last activity: 401
  IDLE1_reproduced=True
  exit=0
  ```
- New `scripts/proposals/2026-12-23-lead-idle1-last-active.md` (HELD: touches `auth.py`; options A/B with diff and test).
- Re-runs on `f3c8227` (`reports/daily/2026-12-23/evidence/lead_on_f3c8227.txt`): `exit0_count=30 of 30`.
- Not re-run: mlro-user's `mob23` driver (read its log; MFA results are consistent with source cited by the skeptic).
- Commit SHA: in the final reply.

## 6. Decisions needed from Nadhir
1. **FZ1 (urgent, carried):** choose option 1 or 2; run a read-only production check for escalated UN/EOCN alerts.
2. **CS-27 look-back (carried):** confirm a refresh + `rescreen_all` ran after 2026-11-18 14:36 UTC.
3. **Freshness cluster (carried):** approve the single "keep and mark delisted, audit per org, notify MLRO" `load()` design (DS1 + L-205 + L-210/PG1 + FG5 + SC1 + RS1).
4. **IDLE1 (new):** option A (real 8 h sliding idle, 14-day cap; maybe shorter for mobile, answers MB6) or option B (absolute 8 h as policy, delete dead code, fix docs).
5. **Risk governance (carried):** RK2 part 1; downgrade-from-high policy.
6. **Threshold cluster, record integrity, disposition/KYT, operator lifecycle (carried):** as on 12-22.

## 7. Next run: carried over
- **Owed by the lead:** none. If master moves, rebuild the venv and re-run all 30 `repro_lead/` scripts (`PYTHONPATH=.`, `PATH=/usr/local/bin:/usr/bin:/bin`).
- **Untested:** whether any deploy-level middleware refreshes session activity (none in `amlkit/`); web behaviour at the 8 h cut-off for a POST in flight; backup codes and trusted-device cookie; real HTTP rate limits; plus the 12-22 list (risk downgrade on MLRO queue, RK3, real purge path, CSV4 all row types, threshold banner, SG5, `documents` UPDATE paths, proxy client IP, SC1 on periodic review, KYT web/STR end to end, MLRO reactivation MFA, freeze page after delisting, real EOCN/UN partial parses, Gemini output, production checks).
- **Landing order:** 1 FZ1 + CS-27; 2 freshness cluster; 3 RK2 part 1; 4 disposition integrity; 5 audit bundle (DC1 + SG2 A/B + TH2); 6 governance cluster; 7 Option B floor; 8 AI audit row; 9 RX1; 10 ED3 with F-2; 11 operator lifecycle (RA1 + TH3); 12 IDLE1 (any time; small).

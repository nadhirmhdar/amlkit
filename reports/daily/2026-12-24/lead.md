# Lead consolidated report: 2026-12-24

## 1. Headline: RED (carried). FZ1 is still the open HIGH item.
New today: lockout and recovery (LK1–LK4, mlro-user). The lead CONFIRMED all of them by running a script against master. None is above LOW-MEDIUM. The real gap is LK4: there is no self-service password reset, so a firm with only one MLRO has no way to recover inside the product.
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975` (`git ls-remote`, 2026-12-24). It has not changed for 31 days, and the newest PR is still #468. All six role branches were there on the first fetch. This is not a no-change run, because mlro-user reports new findings.

## 2. Per role
| Role | Job | One-line result | Evidence quality | My confidence |
|---|---|---|---|---|
| code-reviewer | done (no-change shortcut) | GREEN; CR set carried | `ls-remote`, PR refs | High |
| qa-regression | done (no-change shortcut) | GREEN; 11-24 baseline (3023 passed, 2 skipped) still holds | `ls-remote`, PR list | High |
| red-team | done (targeted suite) | AMBER; 231 tests pass, but none covers the open findings | `evidence/targeted_tests_on_f3c8227.txt` | High (not re-run by lead) |
| compliance-specialist | done (no-change shortcut) | AMBER unchanged; CS-27 look-back still unconfirmed; draft #411 only docs | `ls-remote`, `git log`, `gh api` | High |
| mlro-user | done (driver `lock24`/`lock24b`) | AMBER (low); LK1–LK4 confirmed, LK5 refuted | step table + `mlro-user-evidence/log_lock24*.json` | High. The lead reproduced it. The driver turns off the route limiter (stated) |
| skeptic | done (source read) | LK1 Low-Med, LK2 refuted as defect (deliberate), LK3 Low (=UL1), LK4 Low-Med | file:line in `auth.py`, `routers/account.py`, `admin.py`; not run | High. Line references match master |

## 3. Consolidated findings
| id | Sev (lead) | Raised by | Skeptic | Lead verdict | Action |
|---|---|---|---|---|---|
| L-202 FZ1: escalated sanctions alert creates no freeze obligation | **HIGH** | (carried) | Med-High | CONFIRMED; repro exits 0 today | HELD `2026-12-11-lead-fz1-escalated-freeze.md`; **Nadhir** |
| **L-244 LK1 (new)**: anyone who knows an email can lock that account for 15 min (8 failures, per-account), and can repeat it | **LOW-MEDIUM** | mlro-user (Med) | Low-Med | **CONFIRMED** (`auth.py:73-77`, `:576-583`; lead repro: locked_until set, owner's correct password refused). Not Medium: the emailed break-glass link clears it, and an MLRO can unlock | HELD `scripts/proposals/2026-12-24-lead-lk-lockout-recovery.md` (B); **Nadhir** |
| **L-245 LK2 (new)**: a locked owner sees the generic "Incorrect email or password." even with the correct password | **LOW** | mlro-user (Med) | Refuted (deliberate) | **CONFIRMED behaviour, deliberate for wrong passwords** (`auth.py:550-556`). I side partly with mlro-user: once the correct password is given, telling the owner the account is locked leaks nothing. The same reasoning already backs the "verify your email" exception | HELD proposal (A, small diff) |
| L-246 LK3: when SMTP is unset, the locking attempt shows a specific message (reveals the account exists) | LOW | mlro-user | Low (=UL1) | CONFIRMED (lead repro); **duplicate of UL1/TK1** | Folded into UL1 |
| **L-247 LK4 (new)**: no forgot-password flow; a firm with one MLRO cannot recover inside the product | **LOW-MEDIUM** | mlro-user (Low), skeptic | Low-Med | CONFIRMED (`login.html:122`; only `/profile/change-password` and `admin.py:385-401`) | HELD proposal (C); **Nadhir** |
| LK5 lockout works and is audited | none | mlro-user | Refuted | REFUTED as defect | Closed |
| RT-COV: none of the open findings is pinned by a test | LOW (process) | red-team | Confirmed | PLAUSIBLE (read from the list; matches all 31 lead repros, which fail-to-pass on fix) | Fix PRs must add tests first; `repro_lead/` and `repro_redteam/` are the starting points |
| L-240 IDLE1 (+L-241 MB6) | LOW-MEDIUM | (carried) | Low-Med | CONFIRMED; repro exits 0 | HELD `2026-12-23-lead-idle1-last-active.md`; **Nadhir** |
| L-242 MB7, L-243 MB8 | LOW | (carried) | Low | CONFIRMED | No action / carried |
| L-236 FG5, L-210 FG4, L-205 FG3, DS1/FG1, L-232 PG1, SC1/RS1 | MEDIUM (FG3/FG4/FG5) | (carried) | Medium | CONFIRMED; repros exit 0 | HELD freshness-gate design |
| L-233 RK1, L-234 RK2 | MEDIUM | (carried) | Medium | CONFIRMED; repro exits 0 | HELD `2026-12-21-lead-risk-downgrade-governance.md` |
| DB1/CS-28 | as on 12-22 (skeptic lists High) | (carried) | High | as before | carried |
| All other carried items (PC1/PC1b, BO1, VE1, TK1=UL1, PW1, TH1–TH7, SG1–SG5, DC1–DC6, KY1–KY4, F-1, AI1/2, NT1, RX1, ED3/5, CAL, PO1/6, CH1, CO2, RT4, F2, ST1, FG2, RA1, L-163 CS-27, CSV2–CSV4, …) | as on 12-22 | (carried) | as before | CONFIRMED where a lead repro exists (all exit 0) | HELD / carried |

FIXED on master since the last report: none (master unchanged).

**Adjudication**
- **mlro-user rates LK1 and LK2 Medium; the skeptic rates them Low-Med and refuted.** I put LK1 at LOW-MEDIUM. The lockout cannot last if mail works, because the emailed link clears it, and an MLRO can unlock. What matters is whether production SMTP is configured, and nobody has checked that. I put LK2 at LOW rather than refuted. The design is sound for wrong passwords. Its one flaw is the correct-password case, and that has a cheap fix.
- **LK3 duplicates UL1.** I do not count it as a new item.
- **The skeptic's "what the team missed" point is accepted.** LK1, LK4, MB8 and RA1 together describe one problem: a firm with one MLRO has no way to recover its account. I list LK4 as the item to decide.

## 4. Combined assessment
1. Tier 1 is unchanged: FZ1 and the CS-27 look-back. Master has been frozen for 31 days, and 30 lead proposal files are still unlanded.
2. Authentication blocks attackers well (lockout, MFA, no account enumeration with mail on). It is weak on recovery for legitimate users (LK2, LK4, IDLE1).
3. The freshness cluster is still the biggest structural risk after FZ1.
4. No open finding is pinned by a test. Every fix PR must add its repro as a test.
5. Evidence quality is good: the lead reproduced every new defect claim, and 31 of 31 lead repros exit 0.

## 5. Corrections I made
Branch `routine/2026-12-24-lead`, built on `routine/2026-12-23-lead`. New files only. `amlkit/` is untouched (`git diff --cached --quiet origin/master -- amlkit` → clean). No production, no `/system/*`, no secrets, synthetic data only. Scratch venv from `requirements.txt` + `requirements-dev.txt`; no OCR involved.
- Owed from 12-23: none.
- New `repro_lead/lk1_lk3_anonymous_lockout_2026_12_24.py`, exit 0 on a master worktree:
  ```
  attempt 8 real account : SPECIFIC:Too many failed sign-in attempts. The account is locked and the unlock
  attempt 8 unknown email: GENERIC:Incorrect email or password.
  mail configured, attempt 8: GENERIC:Incorrect email or password.; locked_until=2026-12-24T03:50:36+00:00
  owner with CORRECT password during lock: GENERIC:Incorrect email or password.
  LK1_reproduced=True LK2_reproduced=True LK3_reproduced=True
  exit=0
  ```
  It calls `auth.login()` directly, so the route rate limits are not exercised. In the mail-configured case `_mail_unlock_link` is stubbed to return "sent".
- New `scripts/proposals/2026-12-24-lead-lk-lockout-recovery.md`. HELD because it touches `auth.py` and adds a route. It has three parts: A, a diff for LK2; B, two options for LK1; C, a design for LK4.
- Re-runs on `f3c8227` (`reports/daily/2026-12-24/evidence/lead_on_f3c8227.txt`): `exit0_count=31 of 31`.
- Not re-run: the mlro-user `lock24` driver and red-team's targeted suite. I read their logs and evidence instead.

## 6. Decisions needed from Nadhir
1. **FZ1 (urgent, carried):** choose option 1 or 2, and run a read-only production check for escalated UN/EOCN alerts.
2. **CS-27 look-back (carried):** confirm that a refresh and `rescreen_all` ran after 2026-11-18 14:36 UTC.
3. **Freshness cluster (carried):** approve the single `load()` design.
4. **Production SMTP (new, quick):** confirm `AMLKIT_SMTP_HOST` is set and monitored in production. This decides how bad LK1 is and whether LK3/UL1 can happen in production at all.
5. **Lockout/recovery (new):** LK2 change A, yes or no. LK4: build self-service reset (C), or document Grovisor support as the recovery route for firms with one MLRO.
6. **IDLE1 (carried):** option A or B.
7. **Risk governance, threshold cluster, record integrity, disposition/KYT, operator lifecycle (carried):** as on 12-22.

## 7. Next run: carried over
- **Owed by the lead:** none. If master moves, rebuild the venv and re-run all 31 `repro_lead/` scripts (`PYTHONPATH=.`, `PATH=/usr/local/bin:/usr/bin:/bin`, run from a master worktree).
- **Untested:** the `/login` per-account 3/minute and per-IP 10/minute limits under a sustained lock attack (over HTTP), delivery of the real unlock email, the recovery process in single-operator mode, plus the 12-23 list.
- **Landing order:** 1 FZ1 + CS-27; 2 freshness cluster; 3 RK2 part 1; 4 disposition integrity; 5 audit bundle (DC1 + SG2 A/B + TH2); 6 governance cluster; 7 Option B floor; 8 AI audit row; 9 RX1; 10 ED3 with F-2; 11 operator lifecycle (RA1 + TH3 + LK4); 12 IDLE1 + LK2 A (small, any time).

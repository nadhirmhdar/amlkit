# Lead consolidated report: 2026-12-11

## 1. Headline: RED. New HIGH finding confirmed at runtime: an "escalated" UN/EOCN sanctions alert is final and never creates a freeze obligation (FZ1). In the web UI, an MLRO who disagrees with a staged dismissal is only offered this button.
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975` (`git ls-remote`, 2026-12-11). It has been unchanged since 11-24, eighteen days. Newest PR is still #468; only draft #411 (docs) was updated. All six role branches were present on the first fetch. This is not a no-change run, because mlro-user found FZ1 and red-team widened UL1.

## 2. Per role
| Role | Job | One-line result | Evidence quality | My confidence |
|---|---|---|---|---|
| code-reviewer | done (no-change shortcut) | GREEN; CR-52/53/54 etc. carried | `ls-remote`, PR refs | High |
| qa-regression | done (no-change shortcut) | GREEN; the 11-24 full run (3023/2/0) still applies | `ls-remote`, `git log`, `gh api` | High |
| red-team | done (probe) | Unlock, verify-email and setup pages have no noindex; only unlock copies the token into canonical | runtime probe + evidence file (read by lead) | High |
| compliance-specialist | done (no-change shortcut) | AMBER unchanged; CS-27 still unconfirmed | `ls-remote`, `gh api` | High |
| mlro-user | done (driver `notif11`, `esc11`) | FZ1 High, FZ2 Medium, FZ3 Low, FZ4 refuted | driver JSON logs + page HTML (read by lead) | High (lead runtime repro agrees) |
| skeptic | done (source read) | FZ1 confirmed and wider (plain "Escalate to MLRO" also terminal); rates it Medium-High | file:line, no run | High on facts, not on severity (see 3) |

## 3. Consolidated findings
| id | Sev (lead) | Raised by | Skeptic | Lead verdict | Action |
|---|---|---|---|---|---|
| **L-202 FZ1**: override of a staged dismissal sets `escalated` (`cases/review.py:450`); no freeze unless `true_positive` (`:167`); `escalated` cannot be re-dispositioned (`:315-320`). The same applies to a direct "Escalate to MLRO" (`_macros.html:111`). Mobile uses the same functions | **HIGH (new)** | mlro-user, skeptic | CONFIRMED Med-High | **CONFIRMED at runtime** (repro exit 0: override and escalate give 0 obligations and a refused true_positive; the control true_positive gives 1) | HELD `scripts/proposals/2026-12-11-lead-fz1-escalated-freeze.md`; **Nadhir** |
| L-203 FZ2: no notification on a staged dismissal or an override | LOW-MEDIUM (new) | mlro-user | PLAUSIBLE L-M | **CONFIRMED** (driver log: notification rows unchanged) | Folded into the FZ1 proposal (notify MLROs) |
| L-204 FZ3: the proposing officer is not told about an override | LOW (new) | mlro-user | Low | CONFIRMED (driver log) | Folded into the FZ1 proposal |
| FZ4: notification reach, read and read-all | none | mlro-user | refuted | REFUTED as a defect | Closed |
| **L-186 UL1 (widened)**: `/verify-email` and `/setup` also lack noindex. Only `/unlock` copies the token into canonical | LOW (unchanged) | red-team, skeptic | CONFIRMED Low | **CONFIRMED** (red-team runtime evidence) | HELD 12-03 proposal + addendum `2026-12-11-lead-ul1-addendum-verify-setup-noindex.md` |
| L-197..L-201 CAL1-CAL4, CAL6 | LOW-MEDIUM / LOW | mlro-user, skeptic | as 12-10 | CONFIRMED (CAL repro re-run today: exit 0) | HELD `2026-12-10-lead-cal-compliance-calendar.md` |
| L-189 VE1 | LOW-MEDIUM | red-team, skeptic | L-M | CONFIRMED 12-10 | HELD `2026-12-05-verify-email-get.md`; **Nadhir** |
| L-188 NT1 | MEDIUM-HIGH | mlro-user, skeptic | Med-High | CONFIRMED 12-08 | HELD; **Nadhir** |
| L-166 DB1/CS-28/CR-48, L-170 GEN1 | MEDIUM-HIGH / MEDIUM | 5 roles | High | CONFIRMED 11-24 | HELD; **Nadhir** |
| L-163 CS-27 look-back | HIGH (operational) | compliance, skeptic | carried | unconfirmed (needs production) | **Nadhir** |
| L-192..196 ED3-ED5, CO2, BO1; L-190/191 PO1/PO6; L-183/185 RX1; L-176 F-1, L-177 F-2, L-180 DS1, L-181 RS1, L-178 ST-1, L-182 RT4, L-187 CH1, PO2-PO4, L-184 RX2/4/8 and the older carried set | as 12-10 | | | unchanged (master unchanged) | HELD / carried |

FIXED on master since the last report: none (no commits since `f3c8227`).

**Adjudication.**
- **FZ1 is HIGH. This sides with mlro-user over the skeptic's Medium-High.** The skeptic's mitigation is to propose `true_positive` while the alert is still pending. That works in code, but the web UI does not offer it: a `pending_review` card renders only "Confirm dismissal" and "Override & escalate" (`_macros.html:81-99`). So in the UI, an MLRO who correctly rejects a dismissal of a UN/EOCN hit is led to a terminal state, and that state has no freeze obligation, no 24h tracking and no way forward. The UI still says "Freeze without delay". Two things make it worse:
  - escalated alerts drop out of the `status='open'` work counts (`queries.py:418,439,1260,1588`);
  - the purge guard does not treat them as unresolved (`manager.py:874-877`).
  
  This is a TFS control failure on the path the four-eyes design exists for. Whether the legal clock starts at confirmation is for compliance-specialist; the missing obligation is a defect either way.
- **FZ2 is Low-Medium, as the skeptic rated it, not Medium.** The pending queue is visible. It becomes moot if the FZ1 fix adds MLRO notification.
- **No contradictions.** Red-team's noindex item duplicates UL1 (12-03) and widens it.

## 4. Combined assessment
1. FZ1 is the most serious new defect in weeks. A correct MLRO decision on a UN/EOCN hit leaves no freeze obligation, and nothing in the UI offers a way to fix it.
2. Ask now: check production for `escalated` alerts on UN/EOCN entities (read-only query in the proposal).
3. Master has not changed in eighteen days, so the HELD backlog keeps growing: 13 lead proposals, none applied.
4. Priorities: FZ1 and the CS-27 look-back first, then the Option B floor (NT1/DB1/GEN1), then RX1, then ED3 with F-2. Calendar (A), VE1 and UL1 are quick wins.

## 5. Corrections I made
Branch `routine/2026-12-11-lead`, built on `routine/2026-12-10-lead`. Its `amlkit/` tree is identical to master (`git diff --stat origin/master HEAD -- amlkit` is empty). Only new files were added. No `/system/*` calls, no production calls, synthetic data only. A scratch venv was built from `requirements.txt`; OCR was not relevant today.
- Owed from 12-10: none.
- New `repro_lead/fz1_escalated_no_freeze_2026_12_11.py` (runtime, scratch DB, four-eyes mode). Output:
  ```
  A after propose: status=pending_review
  A after override: status=escalated message='Overridden and escalated.' freeze_obligations=0
    true_positive refused: alert 1 already has a final disposition (status=escalated). ...
  B after escalate: status=escalated freeze_obligations=0
    true_positive refused: alert 2 already has a final disposition (status=escalated). ...
  C control true_positive: status=true_positive freeze_obligations=1
  FZ1_override_no_freeze=True FZ1b_escalate_no_freeze=True control_ok=True
  FZ1_reproduced=True
  exit=0
  ```
  Saved as `reports/daily/2026-12-11/evidence/lead_fz1_on_f3c8227.txt`.
- New HELD `scripts/proposals/2026-12-11-lead-fz1-escalated-freeze.md`. Option 1: make `escalated` an open, MLRO-only actionable state, add an "Override: confirmed match" button that creates the obligation, count escalated alerts in work figures and the purge guard, and notify MLROs. Option 2 is the minimal fix. It includes tests and a production data check.
- New `scripts/proposals/2026-12-11-lead-ul1-addendum-verify-setup-noindex.md`.
- Re-ran `repro_lead/cal_compliance_calendar_2026_12_10.py`: `CAL_reproduced=True`, exit 0.
- Not re-run: the other 16 `repro_lead/` scripts, because master is the same SHA they passed on.
- Commit SHA: in the final reply.

## 6. Decisions needed from Nadhir
1. **FZ1 (new, urgent):** approve option 1 (recommended) or option 2. Run the read-only production check for `escalated` alerts on UN/EOCN entities. Any such alert needs a manual freeze assessment now.
2. **CS-27 look-back (carried):** confirm that a refresh and `rescreen_all` ran after 2026-11-18 14:36 UTC.
3. **Option B exact-name floor (L-166, L-170, L-188):** approve `2026-12-05-lead-nt1-country-floor.md`.
4. **ED3/ED4/ED5:** approve the MLRO-only correction action.
5. **Compliance calendar:** finish it (A+B+C), or ship (A) and hide the page.
6. **VE1 and UL1:** approve the GET-confirm / POST-redeem change and the noindex change (now three templates).
7. CO2, BO1, PO1/PO6, PO2, CH1, RX1 bound, staleness bundle, F-1/F-2, RT4: as on 12-10.

## 7. Next run: carried over
- Owed by the lead: none. If master moves, rebuild the venv and re-run all 18 `repro_lead/` scripts with `PYTHONPATH=.`. `test_entrypoint` needs `PATH=/usr/local/bin:/usr/bin:/bin`.
- Untested:
  - the FZ1 web flow over HTTP by the lead (mlro-user's driver covered it);
  - the mobile UI's handling of escalated alerts;
  - whether production holds escalated UN/EOCN alerts;
  - whether real mail scanners prefetch the verify link;
  - everything on the 12-08 untested list.
- Landing order: FZ1 joins tier 1 alongside CS-27.

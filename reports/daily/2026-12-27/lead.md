# Lead consolidated report: 2026-12-27

## 1. Headline: RED (carried). FZ1 remains the open HIGH item; today's only new input (alert-ageing KPIs, SL1–SL3) is MEDIUM-LOW/LOW and CONFIRMED at runtime.
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975` (`git ls-remote`, 2026-12-27), unchanged for 34 days. No PR opened or merged since #468 (`gh api pulls?sort=updated&direction=desc`: newest activity is draft #411, docs, updated 2026-12-27 00:47 UTC, not re-reviewed). All six role branches present on the first fetch. Not a no-change run: mlro-user reports new findings.

## 2. Per role
| Role | Job | One-line result | Evidence quality | My confidence |
|---|---|---|---|---|
| code-reviewer | done (no-change shortcut) | GREEN; CR set carried | `ls-remote`, PR refs | High |
| qa-regression | done (no-change shortcut) | GREEN; 11-24 baseline (3023 passed, 2 skipped) holds | `ls-remote`, PR list | High |
| red-team | done (minimal, no probe) | AMBER; ten open items unchanged | `ls-remote` | High |
| compliance-specialist | done (no-change shortcut) | AMBER; CS-27 look-back still unconfirmed | `ls-remote`, `git log`, `gh api` | High |
| mlro-user | done (driver `sla27`) | AMBER low; SL1–SL3 confirmed, SL4 plausible, SL5 refuted | step table + `mlro-user-evidence/log_sla27.json` | High (lead reproduced SL1–SL3) |
| skeptic | done (source read + grep) | SL1/SL2 Low, SL3 Medium-Low; dead-code pattern note | file:line, grep; not run | High |

## 3. Consolidated findings
| id | Sev (lead) | Raised by | Skeptic | Lead verdict | Action |
|---|---|---|---|---|---|
| L-202 FZ1: escalated sanctions alert creates no freeze obligation | **HIGH** | (carried) | Med-High | CONFIRMED (12-24 repro; master unchanged) | HELD `2026-12-11-lead-fz1-escalated-freeze.md`; **Nadhir** |
| **L-252 SL3 (new)**: `dashboard_kpis` wired to no route/template/mobile endpoint; no in-app alert-ageing or four-eyes-backlog view; 30-day threshold hard-coded | **MEDIUM-LOW** | mlro-user (med), skeptic (Med-Low) | Confirmed | **CONFIRMED** (grep in repro) | HELD `scripts/proposals/2026-12-27-lead-sl-alert-ageing-kpis.md`; product decision for **Nadhir** |
| **L-253 SL1 (new)**: `sla_breaches` counts `status='open'` only (`queries.py:438-441`); 45-day `pending_review` not a breach (also `avg_alert_age_days`, `queries.py:418-436`) | **LOW** (latent) | mlro-user (med), skeptic (Low) | Confirmed | **CONFIRMED** (runtime) | HELD same proposal |
| **L-254 SL2 (new)**: `alerts_closed_7d` (`queries.py:444-447`) counts pending proposals, since propose sets `dispositioned_at` (`cases/review.py:358-362`) | **LOW** (latent) | mlro-user, skeptic | Confirmed | **CONFIRMED** (runtime) | HELD same proposal |
| SL4: alert queue has no age column | LOW (info) | mlro-user (plausible) | not verified | PLAUSIBLE (template read only) | Folded into SL3 decision |
| SL5: web/mobile counts disagree | none | mlro-user | Refuted | REFUTED | Closed |
| L-251 AP3+AP4 (/apply delivery wording/log) | LOW | (carried 12-26) | Low-Med/Low | CONFIRMED | HELD `2026-12-26-lead-ap-apply-delivery.md` |
| L-248..L-250 FB1–FB3 (PII redaction) | LOW | (carried) | Low | CONFIRMED / PLAUSIBLE (FB3) | HELD `2026-12-25-lead-fb-pii-redaction.md` |
| L-244..L-247 LK1–LK4 | LOW-MED / LOW | (carried) | | CONFIRMED | HELD `2026-12-24-lead-lk-lockout-recovery.md` |
| L-240 IDLE1 (+MB6), MB7, MB8 | LOW-MED / LOW | (carried) | | CONFIRMED | HELD `2026-12-23-lead-idle1-last-active.md` |
| FG5, FG4, FG3, DS1/FG1, PG1, SC1/RS1 | MEDIUM | (carried) | Medium | CONFIRMED | HELD freshness-gate design |
| RK1, RK2 | MEDIUM | (carried) | Medium | CONFIRMED | HELD `2026-12-21-lead-risk-downgrade-governance.md` |
| DB1/CS-28, CS-27 look-back, and all other carried items (as listed 12-22/12-26) | as before | (carried) | as before | as before | HELD / carried |
| RT-COV: no open finding pinned by a test | LOW (process) | (carried) | | PLAUSIBLE | Fix PRs must add repros as tests first |

FIXED on master since the last report: none (master unchanged).

**Adjudication**
- SL1/SL2: LOW, siding with the skeptic over mlro-user's Medium. The function has no caller (confirmed by grep), so no MLRO sees a wrong number today. They must be fixed before or with any wiring, otherwise they become Medium.
- SL3: MEDIUM-LOW. A real product gap (no view of stuck alerts or the four-eyes backlog), but not an AML/CFT control failure on its own: open alerts are visible in the queue, and the alert panel shows Created. The sharper control for sanctions alerts is FZ1, not a 30-day SLA.
- Skeptic's "dead-code family" note (IDLE1 `update_session_activity`, now `dashboard_kpis`) accepted as a process item; an unreferenced-function sweep is a cheap next probe (owed below).
- mlro-user still rates RK1/RK2/TH1/TH4/NT1 High and the skeptic DB1/CS-28 High; lead ratings stand (only FZ1 HIGH), no new evidence today.

## 4. Combined assessment
1. Tier 1 unchanged: FZ1 and the CS-27 look-back; master frozen 34 days; 33 lead proposals unlanded.
2. New today: the product has a tested KPI function no operator can see, and its SLA predicate ignores the four-eyes backlog.
3. The freshness cluster remains the largest structural risk after FZ1.
4. Four of six roles used the no-change shortcut; yield stays at one small cluster per day.
5. Evidence quality good: the new claims were reproduced at runtime by the lead.

## 5. Corrections I made
Branch `routine/2026-12-27-lead`, built on `routine/2026-12-26-lead` (ancestor of master `f3c8227`; `git diff origin/master -- amlkit tests` empty). New files only; no production, no `/system/*`, no secrets, synthetic data. Owed from 12-26: none.
- New `repro_lead/sl1_sl3_alert_ageing_kpis_2026_12_27.py`, exit 0 on master `f3c8227` (scratch venv from `requirements.txt` + `requirements-dev.txt`, `PYTHONPATH=. PATH=/usr/local/bin:/usr/bin:/bin`):
  ```
  alerts older than 30d: 2 | sla_breaches: 1 | alerts_closed_7d: 1 (no alert is actually closed)
  references outside queries.py: []
  review.py propose sets dispositioned_at: True
  SL1=True SL2=True SL3=True reproduced=True
  exit=0
  ```
  Existing `tests/test_dashboard_kpis.py`: `4 passed in 1.66s` (it asserts only `sla_breaches >= 0`, so it does not pin SL1).
- New `scripts/proposals/2026-12-27-lead-sl-alert-ageing-kpis.md`: HELD (changes `queries.py`). Proposed diff: count `pending_review` in breach/age, exclude it from closed, parameterise the threshold; wiring is a product decision.
- Not re-run: the 33 earlier `repro_lead/` scripts (master unchanged), the mlro-user driver, OCR (not involved).

## 6. Decisions needed from Nadhir
1. **FZ1 (urgent, carried):** choose option 1 or 2; run a read-only production check for escalated UN/EOCN alerts.
2. **CS-27 look-back (carried):** confirm a refresh and `rescreen_all` ran after 2026-11-18 14:36 UTC.
3. **Freshness cluster (carried):** approve the single `load()` design.
4. **Production SMTP (carried):** confirm `AMLKIT_SMTP_HOST`/`AMLKIT_QUOTE_TO` in Cloud Run; check `/admin/applications` for `not_configured`/`failed` rows.
5. **SL (new):** wire alert-ageing KPIs to `/dashboard` + queue age column (with the SL1/SL2 predicate fix), or delete `dashboard_kpis` as dead code. Decide whether sanctions alerts get a short separate ageing threshold.
6. **AP, FB (carried):** /apply wording + ERROR log; `pii.py` regex fix.
7. **Routine cadence (carried, 3 days):** weekly runs plus runs on any master/PR change while master is frozen.
8. IDLE1, risk governance, lockout and other clusters: as on 12-22/12-24.

## 7. Next run: carried over
- **Owed by the lead:** an unreferenced-public-function sweep over `amlkit/` (grep or vulture, local only) to enumerate the dead-code family; report results as a list, no edits. If master moves, rebuild the venv and re-run all 34 `repro_lead/` scripts.
- **Untested:** rendered alert queue (SL4); /apply rate limits at runtime; super-admin applications viewer; real unlock/quotation email delivery; plus the 12-23 list.
- **Landing order:** as on 12-25; SL1/SL2 predicate fix beside the AP/FB small items; SL3 wiring after Nadhir's decision.

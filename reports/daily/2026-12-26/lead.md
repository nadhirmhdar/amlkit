# Lead consolidated report: 2026-12-26

## 1. Headline: RED (carried). FZ1 is still the open HIGH item; today's only new input (/apply delivery, AP3/AP4) is LOW and CONFIRMED at runtime.
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975` (`git ls-remote`, 2026-12-26), unchanged for 33 days. No PR opened or merged since #468; only draft #411 (docs) was updated (2026-12-26 00:47 UTC, not re-reviewed). All six role branches were present on the first fetch. Not a no-change run: mlro-user reports new findings.

## 2. Per role
| Role | Job | One-line result | Evidence quality | My confidence |
|---|---|---|---|---|
| code-reviewer | done (no-change shortcut) | GREEN; CR set carried | `ls-remote`, PR refs | High |
| qa-regression | done (no-change shortcut) | GREEN; 11-24 baseline (3023 passed, 2 skipped) holds | `ls-remote`, PR list | High |
| red-team | done (minimal, no probe) | AMBER; ten open items unchanged; repeats "pause/slow the routine" | `ls-remote` | High |
| compliance-specialist | done (no-change shortcut) | AMBER; CS-27 look-back still unconfirmed | `ls-remote`, `git log`, `gh api` | High |
| mlro-user | done (driver `apply26`) | GREEN; /apply validation, consent, CSRF, header-injection, XSS, honeypot, tenant isolation hold; AP3/AP4 low | step table + `mlro-user-evidence/log_apply26.json` | High (lead reproduced AP3/AP4) |
| skeptic | done (source read) | AP1/AP2 REFUTED agreed; AP3 Low-Med, AP4 Low CONFIRMED by reading `public.py`/`apply_thanks.html` | file:line, not run | High, with one correction (below) |

## 3. Consolidated findings
| id | Sev (lead) | Raised by | Skeptic | Lead verdict | Action |
|---|---|---|---|---|---|
| L-202 FZ1: escalated sanctions alert creates no freeze obligation | **HIGH** | (carried) | Med-High | CONFIRMED (12-24 repro; master unchanged) | HELD `2026-12-11-lead-fz1-escalated-freeze.md`; **Nadhir** |
| **L-251 AP3+AP4 (new)**: /apply redirects to the same "The Grovisor team has your details" page whether the notice was sent, not configured, failed, or a honeypot; not_configured only prints to stdout | **LOW** | mlro-user (AP3 low, AP4 plausible), skeptic (AP3 Low-Med, AP4 Low) | Confirmed | **CONFIRMED** (runtime, §5) | HELD `scripts/proposals/2026-12-26-lead-ap-apply-delivery.md`; operator check for **Nadhir** |
| AP5: 5/hour, 30/day per-IP limits on /apply | none (note) | mlro-user (not tested), skeptic | present | CONFIRMED present (`public.py:80-81`), not exercised | No action; shared-NAT note only |
| AP1, AP2: /apply validation and tenant visibility | none | mlro-user | Refuted | REFUTED as defects | Closed |
| L-248 FB2, L-249 FB1, L-250 FB3 (PII redaction) | LOW | (carried 12-25) | Low | CONFIRMED / PLAUSIBLE (FB3) | HELD `2026-12-25-lead-fb-pii-redaction.md` |
| L-244 LK1, L-247 LK4; L-245 LK2; L-246 LK3(=UL1) | LOW-MED / LOW | (carried) | | CONFIRMED | HELD `2026-12-24-lead-lk-lockout-recovery.md` |
| L-240 IDLE1 (+MB6), MB7, MB8 | LOW-MED / LOW | (carried) | | CONFIRMED | HELD `2026-12-23-lead-idle1-last-active.md` |
| FG5, FG4, FG3, DS1/FG1, PG1, SC1/RS1 | MEDIUM | (carried; red-team) | Medium | CONFIRMED | HELD freshness-gate design |
| RK1, RK2 | MEDIUM | (carried) | Medium | CONFIRMED | HELD `2026-12-21-lead-risk-downgrade-governance.md` |
| DB1/CS-28, CS-27 look-back, and all other carried items (PC1/PC1b, BO1, VE1, TK1=UL1, PW1, TH1–TH7, SG1–SG5, DC1–DC6, KY1–KY4, F-1, AI1/2, NT1, RX1, ED3/5, CAL, PO1/6, CH1, CO2, RT4, F2, ST1, FG2, RA1, CSV2–CSV4, …) | as on 12-22 | (carried) | as before | as before | HELD / carried |
| RT-COV: no open finding is pinned by a test | LOW (process) | (carried) | | PLAUSIBLE | Fix PRs must add repros as tests first |

FIXED on master since the last report: none (master unchanged).

**Adjudication**
- AP3/AP4: LOW, not the skeptic's Low-Medium. This is pre-sales lead capture, not an AML/CFT control; the row is kept and visible in `/admin/applications`. Correction to the skeptic: a *failed* SMTP send is already logged at ERROR (`mail.py:574-579`, `logger.exception`), so it is alertable today; only the not_configured path is a bare `print` (`mail.py:557-562`). Honeypot parity is intentional and must survive any fix; the proposal rewords the page neutrally rather than branching.
- mlro-user's "still open" list again rates RK1/RK2/TH1/TH4/NT1 High; the skeptic rates DB1/CS-28 High. Lead ratings stand (only FZ1 HIGH), as adjudicated on 12-22/12-25; no new evidence today.
- Duplicates: AP3 is the /apply instance of the known "SMTP not configured" note in CLAUDE.md; not a new class.

## 4. Combined assessment
1. Tier 1 unchanged: FZ1 and the CS-27 look-back; master frozen 33 days; 32 lead proposals unlanded.
2. The public /apply form is sound on security and privacy; its only issue is an over-confident thank-you sentence.
3. The freshness cluster remains the largest structural risk after FZ1.
4. Four of six roles used the no-change shortcut; marginal yield is now one LOW per day.
5. Evidence quality good: the one new claim was reproduced at runtime by the lead.

## 5. Corrections I made
Branch `routine/2026-12-26-lead`, built on `routine/2026-12-25-lead`. New files only; `amlkit/` untouched. No production, no `/system/*`, no secrets, synthetic data, fake SMTP. Owed from 12-25: none.
- New `repro_lead/ap3_ap4_apply_delivery_2026_12_26.py`, exit 0 on master `f3c8227` (scratch venv from `requirements.txt` + `requirements-dev.txt`, `PYTHONPATH=. PATH=/usr/local/bin:/usr/bin:/bin`):
  ```
  amlkit: SMTP send FAILED for quotation request #2; it is saved in the applications table.
  not_configured: redirect -> /apply/thanks
  failed: redirect -> /apply/thanks
  honeypot: redirect -> /apply/thanks
  stored rows: [(1, 'not_configured'), (2, 'failed')]
  thanks page claims receipt: True
  AP3_AP4_reproduced=True
  exit=0
  ```
  (An `OSError: synthetic SMTP failure` traceback precedes this: it is `logger.exception` at ERROR, which is the evidence for the skeptic correction.)
- New `scripts/proposals/2026-12-26-lead-ap-apply-delivery.md`: HELD (changes `mail.py` and a template). Proposed diff: log not_configured at ERROR; neutral thank-you wording with a fallback contact. Not applied.
- Not re-run: the 32 earlier `repro_lead/` scripts (master unchanged), the mlro-user driver, OCR (not involved).

## 6. Decisions needed from Nadhir
1. **FZ1 (urgent, carried):** choose option 1 or 2; run a read-only production check for escalated UN/EOCN alerts.
2. **CS-27 look-back (carried):** confirm a refresh and `rescreen_all` ran after 2026-11-18 14:36 UTC.
3. **Freshness cluster (carried):** approve the single `load()` design.
4. **Production SMTP (carried + new):** confirm `AMLKIT_SMTP_HOST`/`AMLKIT_QUOTE_TO` are set in Cloud Run; check `/admin/applications` for `not_configured`/`failed` rows (lost leads). Same SMTP question gates LK2 A and the unlock mail.
5. **AP (new, small):** approve the /apply wording + ERROR log change.
6. **FB (carried):** `pii.py` regex fix; (a) IBAN/phone patterns or (b) wording only.
7. **Routine cadence (carried, now 2 days):** weekly runs plus runs on any master/PR change while master is frozen.
8. IDLE1, risk governance, lockout and other clusters: as on 12-22/12-24.

## 7. Next run: carried over
- **Owed by the lead:** none. If master moves, rebuild the venv and re-run all 33 `repro_lead/` scripts.
- **Untested:** /apply rate limits at runtime; the super-admin applications viewer; the feedback widget in a browser; real unlock and quotation email delivery; plus the 12-23 list.
- **Landing order:** as on 12-25, with the AP wording/log change added beside the FB2 regex fix as a small item.

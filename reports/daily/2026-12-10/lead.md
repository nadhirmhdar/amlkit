# Lead consolidated report: 2026-12-10

## 1. Headline: AMBER. Master has been unchanged for seventeen days. New today: the compliance calendar is half-built (CAL1-CAL4, plus CAL6 found by the lead: reminders are never sent), and VE1 is now confirmed at runtime.
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975` (`git ls-remote`, 2026-12-10), unchanged since 11-24. Newest PR is still #468; only draft #411 (docs) was updated. All six role branches were present on the first fetch. This is not a no-change run, because red-team and mlro-user brought new evidence.

## 2. Per role
| Role | Job | One-line result | Evidence quality | My confidence |
|---|---|---|---|---|
| code-reviewer | done (no-change shortcut) | GREEN; CR-52/53/54 etc. carried | `ls-remote`, PR refs | High |
| qa-regression | done (no-change shortcut) | GREEN; 11-24 full run (3023/2/0) still applies | `ls-remote`, `git log`, `gh api` | High |
| red-team | done (probe) | VE1 reproduced at runtime: a GET of `/verify-email` burns the token and gives a non-MLRO fetcher a working session; MLRO MFA lock holds | probe + evidence `probe_verify_email_get_on_f3c8227.txt` (read by lead) | High |
| compliance-specialist | done (no-change shortcut) | AMBER unchanged; CS-27 still unconfirmed | `ls-remote`, `gh api` | High |
| mlro-user | done (driver `cal10`) | CAL1-CAL4 confirmed, CAL5 refuted (isolation, roles, escaping, audit OK) | driver log JSON + page HTML | High (lead code read agrees) |
| skeptic | done (source read) | Confirms VE1 and CAL1-CAL4; rates CAL1-3 Low-Medium; asks whether reminders are sent | file:line | High |

## 3. Consolidated findings
| id | Sev (lead) | Raised by | Skeptic | Lead verdict | Action |
|---|---|---|---|---|---|
| **L-197 CAL1** due-today shown "past due" (`api/routers/compliance.py:47`, date string vs timestamp; UTC not UAE day) | **LOW-MEDIUM (new)** | mlro-user, skeptic | CONFIRMED L-M | **CONFIRMED** (code read + repro exit 0) | HELD `scripts/proposals/2026-12-10-lead-cal-compliance-calendar.md` (A) |
| **L-198 CAL2** nothing can complete a deadline; recurrence never rolls (`_DeadlineUpdate` `compliance.py:67-71` has no `completed_at`; no writer anywhere) | **LOW-MEDIUM (new)** | mlro-user, skeptic | CONFIRMED L-M | **CONFIRMED** | HELD same file (B) |
| **L-199 CAL3** calendar has no add/edit/done UI and no menu link | **LOW-MEDIUM (new)** | mlro-user, skeptic | CONFIRMED L-M | **CONFIRMED** (grep: no template links `/compliance/calendar`) | HELD same file (C); **Nadhir**: is it a product feature? |
| **L-200 CAL4** empty title on PATCH silently ignored (`compliance.py:150`); no title cap | LOW (new) | mlro-user, skeptic | CONFIRMED Low | **CONFIRMED** | HELD same file (A) |
| **L-201 CAL6** `reminder_days_before` (`db.py:813`) is only SELECTed (`queries.py:1374,1386`); no code sends reminders and the API cannot set it | LOW (new, lead) | lead (answers skeptic's open question) | n/a | **CONFIRMED** (repro: only `db.py`, `queries.py` mention it) | HELD same file (C) |
| CAL5 role/tenant/validation/escaping/audit | none | mlro-user | refuted | **REFUTED** as a defect | Closed |
| **L-189 VE1** GET `/verify-email` (`api/routers/auth.py:369`) redeems the token and mints a session | **LOW-MEDIUM** (unchanged) | red-team, skeptic | CONFIRMED L-M | **CONFIRMED** at runtime (upgraded from 12-05 source read) | HELD `scripts/proposals/2026-12-05-verify-email-get.md`; **Nadhir** |
| L-196 CO2 privacy notice silent on vendor access | LOW | mlro-user, skeptic | Low | CONFIRMED 12-09 | HELD `2026-12-09-lead-co2-vendor-access-disclosure.md`; **Nadhir** |
| L-195 BO1 invoice events unordered | LOW | red-team, skeptic | Low | CONFIRMED 12-08/12-09 | HELD `2026-12-08-billing-invoice-order.md` |
| L-192..194 ED3/ED4/ED5 | MEDIUM / LOW / LOW | mlro-user, skeptic | agree | CONFIRMED 12-08 | HELD; **Nadhir** |
| L-190 PO1 / L-191 PO6 | LOW-MEDIUM / LOW | mlro-user, skeptic | Low | CONFIRMED 12-08 | HELD; **Nadhir** |
| L-188 NT1 | MEDIUM-HIGH | mlro-user, skeptic | Med-High | CONFIRMED 12-08 | HELD 12-05; **Nadhir** |
| L-166 DB1/CS-28/CR-48, L-170 GEN1 | MEDIUM-HIGH / MEDIUM | 5 roles | High | CONFIRMED 11-24 | HELD; **Nadhir** |
| L-163 CS-27 look-back | HIGH (operational) | compliance, skeptic | carried | unconfirmed (needs production) | **Nadhir** |
| L-183/185 RX1, L-176 F-1, L-177 F-2, L-180 DS1, L-181 RS1, L-178 ST-1, L-182 RT4, L-186 UL1, L-187 CH1, PO2-PO4, L-184 RX2/4/8 and the older carried set | as 12-08 | | | unchanged (master unchanged) | HELD / carried |

FIXED on master since the last report: none (no commits since `f3c8227`).

**Adjudication.**
- **CAL1-CAL3 severity:** mlro-user says Medium, skeptic Low-Medium. I side with the skeptic: the page is unlinked, a reminder aid rather than a control, and no filing depends on it. It rises to Medium if Nadhir markets the calendar as the firm's deadline tracker. CAL1 is the cheapest fix and should go first.
- **VE1:** severity stays Low-Medium. The runtime proof matches the source read. The real exposure (mail scanners actually prefetching) cannot be tested locally. MLRO accounts are protected by the MFA lock.
- **No contradictions** between roles. The skeptic's RED is its carried DB1/CS-28 roll-up; I keep AMBER as on previous days.

## 4. Combined assessment
1. Seventeen days with no application change: nothing regresses, nothing gets fixed.
2. The compliance calendar is a visible half-built feature (schema + API, no workflow, no reminders). Either finish it or hide it.
3. VE1 now has runtime proof. Same pattern as the already-fixed `/unlock/{token}` (GET confirms, POST redeems).
4. Priorities are unchanged: CS-27 + Option B floor first, then RX1, then ED3 with F-2; calendar (A) is a quick win.

## 5. Corrections I made
Branch `routine/2026-12-10-lead`, built on `routine/2026-12-09-lead` (whose `amlkit/` tree is identical to master: `git diff --stat origin/master HEAD -- amlkit` is empty). New files only. No `/system/*`, no production calls. No venv in this container (`import fastapi` fails), so verification was static plus red-team's runtime evidence; OCR not relevant today.
- Owed from 12-09: none.
- New `repro_lead/cal_compliance_calendar_2026_12_10.py`:
  ```
  cal1_string_compare_present=True
  cal1_due_today_flagged_overdue=True
  cal2_no_completed_at_write=True writers=[]
  cal6_reminder_only_in=['amlkit/db.py', 'amlkit/queries.py'] unused=True
  CAL_reproduced=True
  exit=0
  ```
  Saved as `reports/daily/2026-12-10/evidence/lead_cal_on_f3c8227.txt`.
- New HELD `scripts/proposals/2026-12-10-lead-cal-compliance-calendar.md` (A: date compare in UAE day + title validation; B: complete endpoint + recurrence roll; C: UI, menu link, reminders or drop the column; tests).
- Not re-run: the 16 earlier `repro_lead/` scripts and red-team's VE1 probe (no venv; master is the same SHA they passed on).
- Commit SHA: in the final reply.

## 6. Decisions needed from Nadhir
1. **CS-27 look-back (urgent, carried):** confirm a refresh + `rescreen_all` ran after 2026-11-18 14:36 UTC.
2. **Option B exact-name floor (L-166 + L-170 + L-188):** approve `2026-12-05-lead-nt1-country-floor.md`.
3. **ED3/ED4/ED5:** approve the MLRO-only correction action.
4. **Compliance calendar (new):** is it a customer-facing feature? Finish it (A+B+C) or ship (A) and hide the page.
5. **VE1:** approve the GET-confirm / POST-redeem change (`2026-12-05-verify-email-get.md`).
6. **CO2:** approve "Support access" wording on `/privacy`, checked against the contract/DPA.
7. **BO1:** before billing goes live, choose re-fetch-the-subscription (recommended) or a separate invoice marker.
8. PO1/PO6, PO2, CH1, RX1 bound, UL1, staleness bundle, F-1/F-2, RT4: as 12-06.

## 7. Next run: carried over
- Owed by the lead: none. If master moves, rebuild the venv (`requirements.txt` + `requirements-dev.txt`; OCR skipped without passporteye) and re-run all 17 `repro_lead/` scripts with `PYTHONPATH=.` (test_entrypoint needs `PATH=/usr/local/bin:/usr/bin:/bin`).
- Untested: whether real mail scanners prefetch the verify link; how the calendar is presented to customers; UAE-timezone behaviour of CAL1 at runtime; production super-admin grants; contract/DPA wording; everything on the 12-08 untested list.
- Landing order: as 12-09, with calendar (A) and VE1 added to tier (8).

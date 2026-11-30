# Lead consolidated report: 2026-11-30

## 1. Headline: AMBER (master unchanged for the seventh day; one new LOW finding, RT4, confirmed; RT5 refuted)
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975` (`git ls-remote`, today). This is the same SHA as the 11-24 to 11-29 lead reports, and no PR has been opened or merged since #468. All six role branches were present on the first fetch. Run date 2026-11-30 UTC. This is not a "no change" run, because mlro-user raised RT3 to RT6.

## 2. Per role
| Role | Job | One-line result | Evidence quality | My confidence |
|---|---|---|---|---|
| code-reviewer | done (no-change shortcut) | GREEN; CR-52/53/54 carried | `ls-remote` only | High |
| qa-regression | done (no-change shortcut) | GREEN; 11-24 full run (3023/2/0) still applies | `ls-remote`, `git log` | High |
| red-team | done | UAE PASS customer-flow tenant probe: cross-org start and callback, replay and purpose confusion all refused; the control case writes 1 row with the right `org_id` | script + evidence file | High (not re-run; consistent with the documented binding) |
| compliance-specialist | done (no-change shortcut) | AMBER unchanged; CS-27 look-back still unconfirmed | `ls-remote`, PR list | High |
| mlro-user | done | Retention walk-through: RT3 refuted, RT4 CSV gap, RT5 "no disposal route", RT6 closure history | driver + JSON evidence | High for RT3/RT4; RT5 wrong (it looked at the UI and routes only) |
| skeptic | done | RT5 REFUTED (`purge_expired` + script), RT4 CONFIRMED Low | file:line | High (I verified both) |

## 3. Consolidated findings
| id | Sev (lead) | Raised by | Skeptic | Lead verdict | Action |
|---|---|---|---|---|---|
| **L-182 RT4** `/customers.csv` (web + mobile) has no `exit_date` / `retention_until` | **LOW (new)** | mlro-user, skeptic | Low | **CONFIRMED**: `rt4_` exit 0; header at `routers/customers.py:664-666` and `mobile.py:1512-1513`; `_CUSTOMER_SELECT` (`queries.py:622`) selects neither column | HELD `scripts/proposals/2026-11-30-lead-customers-csv-retention.md` |
| RT5 no disposal route after retention lapses | INFO (UX only) | mlro-user | REFUTED | **REFUTED** as a missing feature: `cases/manager.py:884` `purge_expired`, gated at `:935` (`AMLKIT_PURGE_ENABLED`), blockers at `:854`, `scripts/purge_expired_customers.py`. What remains true is that there is no in-app view or trigger | Closed. A purge-preview page is optional (see §6) |
| RT6 `exit_date` cleared on reactivate | INFO | mlro-user | not verified | **CONFIRMED as designed**: `manager.py:844` sets NULL, and the audit row keeps `previous_exit_date`/`previous_exit_reason` (`:848-851`). `customer.html:59` shows exit info only while closed | No action; folded into the RT4 proposal |
| RT3 retention stamped, visible, extend-only | none | mlro-user, skeptic | REFUTED | REFUTED as a defect | Closed |
| Red-team UAE PASS customer-flow tenant probe | none | red-team | REFUTED | REFUTED as a weakness (role evidence; not re-run) | Closed. Still untested: rate limit, oversize `state`, the SOP2/SOP3 link rule end to end |
| L-181 RS1 rescreen on stale lists | LOW-MEDIUM | mlro-user, skeptic | Medium | CONFIRMED, `rs1_` exit 0 today | HELD 11-29 proposal (staleness bundle) |
| L-180 DS1 any-one-fresh gate | LOW-MEDIUM | skeptic, lead | Medium | CONFIRMED, `ds1_` exit 0 today | HELD 11-27 proposal; **Nadhir: block or warn** |
| L-178 ST-1 = SS2 (web + mobile) | LOW-MEDIUM | lead, mlro-user, skeptic | Medium | CONFIRMED, `st1_` exit 0 today | HELD 11-26 proposal |
| L-176 F-1 disposition race | LOW-MEDIUM | compliance | Low-Med | CONFIRMED, `f1_` exit 0 today | HELD 11-24 proposal |
| L-177 F-2 onboard commit-before-screen | LOW | compliance | — | CONFIRMED, `f2_` exit 0 today | HELD 11-25 proposal |
| L-179 HP5 + MS2 wording, MS3 | LOW / INFO | mlro-user | Low | CONFIRMED 11-26/11-28 | HELD (bundle) |
| L-166 DB1 / CS-28 / CR-48 | MEDIUM-HIGH | 5 roles | High | CONFIRMED 11-24 | HELD 11-20 §1; **Nadhir** |
| L-163 CS-27 look-back | HIGH (operational) | compliance, skeptic | carried | post-deploy re-screen **unconfirmed** | **Nadhir** |
| PC1/PC1b, L-174, L-175, L-172/L-171, L-170, L-168, L-167, CS-30, L-164, L-162, L-159, L-161, L-156, L-173, L-169, CR-52/53/54, CS-31, SL2, CR-50/51, HP2 and the older carried set | as 11-29 | | | unchanged (master unchanged) | HELD/carried as 11-29 |

**Adjudication:**
- **RT5.** I side with the skeptic. The feature exists as a script with a dry run, an env gate and a blocker check, so this is not a missing control. The remaining UX point, that there is no in-app purge preview, is INFO.
- **RT4.** I agree it is LOW. It matters more now that the purge path is known to exist, because the CSV is the natural pre-purge worklist.
- **Skeptic's process note.** The note says roles should grep `scripts/` before filing "no route". I record it as a fact; profiles are not changed by the lead.

## 4. Combined assessment
1. There has been no application change for seven days. The full suite is green on this SHA (QA 3023/2/0, 11-24).
2. Retention handling is sound end to end. The only gap is the export columns (RT4).
3. UAE PASS state binding has now held for both the operator flow (11-29) and the customer flow (11-30, tenant-crossing included).
4. DS1, ST-1, F-1, F-2 and RS1 all still reproduce on master (exit 0 today).
5. CS-27 is still the most urgent item. Every item at Medium or above is held for an owner decision.

## 5. Corrections I made
Scratch venv (Python 3.11, `requirements.txt` only; OCR not exercised), `PYTHONPATH=.`, `PATH=/usr/local/bin:/usr/bin:/bin`. Branch `routine/2026-11-30-lead` is built on `routine/2026-11-29-lead`, and its app code is identical to master (`git diff --stat origin/master -- amlkit` was empty). No existing file was edited, no `/system/*` endpoint was called, and there was no network traffic beyond git and pip.
- Owed from 11-29: none.
- New `repro_lead/rt4_csv_no_retention_2026_11_30.py`, an AST check of the `customers_csv` header. Exit 0 means the defect is present.
- New HELD proposal `scripts/proposals/2026-11-30-lead-customers-csv-retention.md`, with columns appended at the end for web and mobile, the `_CUSTOMER_SELECT` change, and the tests to add.
- Exit codes today:
  ```
  rt4_csv_no_retention_2026_11_30.py exit=0
  rs1_rescreen_on_stale_lists_2026_11_29.py exit=0
  ds1_partial_stale_gate_2026_11_27.py exit=0
  f1_disposition_race_2026_11_24.py exit=0
  f2_onboard_commit_before_screen_2026_11_25.py exit=0
  st1_adhoc_screen_on_stale_lists_2026_11_26.py exit=0
  customers.csv header: ['reference', 'full_name', 'customer_type', 'sector', 'status', 'rating', 'risk_score', 'open_alerts', 'last_screened', 'review_overdue']
  missing: ['retention_until', 'exit_date']
  ```
- Evidence: `reports/daily/2026-11-30/evidence/lead_checks_2026_11_30_on_f3c8227.txt`. Commit SHA: in the final reply.

## 6. Decisions needed from Nadhir
1. **CS-27 look-back (urgent, carried):** confirm that a refresh plus `rescreen_all` ran after 2026-11-18 14:36 UTC, review its alerts (UN first), and record the window (from at least 2026-10-04).
2. **Exact-name floor (L-166 + L-170):** Option B is recommended, with DB2 in the same PR.
3. **Staleness bundle (DS1 + ST-1/SS2 web+mobile + RS1 + MS3 + HP5/MS2):**
   - Onboarding: block unless UN and UAE are both fresh.
   - Ad-hoc `/screen` and `/admin/rescreen`: label the result rather than refuse it.
   - All of it in one PR.
4. **F-1:** approve the status guard. **F-2:** approve the `onboarding_incomplete` marking.
5. **RT4:** approve adding the two CSV columns. This is low risk and could ride with any PR. Separately, decide whether you want an MLRO-only read-only "purge preview" page (a dry run of `purge_expired`) or keep purging script-only. I recommend script-only plus RT4 for now.
6. Delisting (L-171/172/174/175) and the rest of the carried list are as on 11-29.

## 7. Next run: carried over
- Owed by the lead: none.
- Still untested by anyone:
  - `/admin/rescreen` over HTTP with a new designation on stale vs fresh lists
  - the scheduled rescreen path (out of bounds)
  - F-1 with two real writers
  - a full render of `_alert_panel.html`
  - whether CI runs `tests/test_entrypoint.py`
  - DS1 over HTTP
  - UAE PASS SOP2/SOP3 linking end to end, the UAE PASS rate limit, oversize `state`
  - retention extension after a later transaction or STR on a closed customer
  - a `purge_expired` dry run on seeded expired data
- If master moves in screening, review, freeze, onboarding, ingest or export code, re-run `rt4_`, `rs1_`, `ds1_`, `st1_`, `f1_`, `f2_`.
- Landing order (unchanged, with RT4 added to step 6):
  1. CS-27 follow-ups with L-166/L-170 + DB2
  2. L-168 + CR-49
  3. the delisting set with F-1
  4. L-169
  5. the staleness bundle
  6. F-2, EV1+EV4, CR-52, RT4 and the rest

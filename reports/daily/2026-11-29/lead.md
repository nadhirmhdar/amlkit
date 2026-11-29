# Lead consolidated report: 2026-11-29

## 1. Headline: AMBER (master unchanged for the sixth day; one new instance of the stale-list pattern, RS1, confirmed)
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975` (`git ls-remote`, today), the same SHA as the 11-24 to 11-28 lead reports. No PR has been opened or merged since #468. Compliance reports that only draft #411 was updated (docs only). All six role branches were present on the first fetch. Run date 2026-11-29 UTC. This is not a "no change" run, because mlro-user raised RS1.

## 2. Per role
| Role | Job | One-line result | Evidence quality | My confidence |
|---|---|---|---|---|
| code-reviewer | done (no-change shortcut) | GREEN; CR-52/53/54 carried | `ls-remote` only | High |
| qa-regression | done (no-change shortcut) | GREEN; 11-24 full run (3023/2/0) still applies | `ls-remote`, `git log` | High |
| red-team | done | UAE PASS operator callback: 13 bad-state cases all refused before token exchange, 0 sessions minted | script + evidence file | High (agrees with the documented cookie + DB-row binding) |
| compliance-specialist | done (no-change shortcut) | AMBER unchanged; CS-27 look-back still unconfirmed | `ls-remote`, PR list | High |
| mlro-user | done | RS1: `/admin/rescreen` shows the same success flash on 5-day-old lists; RS2 banner PLAUSIBLE | driver + JSON evidence | High for RS1 (independently reproduced) |
| skeptic | done | RS1 CONFIRMED, Medium (code read); red-team probe agreed | file:line | Medium (did not run anything) |

Note: the code-reviewer and red-team branches are long-lived and differ widely from master (`git diff --stat`). Only their report and repro files were used.

## 3. Consolidated findings
| id | Sev (lead) | Raised by | Skeptic | Lead verdict | Action |
|---|---|---|---|---|---|
| **L-181 RS1** manual `/admin/rescreen` reports success on stale lists; the audit row has no list age | **LOW-MEDIUM (new)** | mlro-user, skeptic | Medium | **CONFIRMED**: `rs1_` exit 0 (outcome `{'screened': 1, 'alerts': 0, 'unscreenable': 0}` both fresh and stale; no freshness call in route or `rescreen_all`) | HELD `scripts/proposals/2026-11-29-lead-rescreen-stale-notice.md` (staleness bundle) |
| RS2 no stale banner on `/admin` | INFO | mlro-user | — | PLAUSIBLE (text grep only) | Covered by the RS1 flash proposal |
| Red-team UAE PASS callback probe | none | red-team | REFUTED | REFUTED as a weakness (role evidence; not re-run) | Closed. The SOP2/SOP3 link rule, signed-in customer callback, rate limit and oversize `state` are still untested |
| L-178 ST-1 = SS2 (web + mobile) | LOW-MEDIUM | lead, mlro-user, skeptic | Medium | CONFIRMED, `st1_` exit 0 today | HELD 11-26 proposal |
| L-180 DS1 any-one-fresh gate | LOW-MEDIUM | skeptic, lead | Medium | CONFIRMED, `ds1_` exit 0 today | HELD 11-27 proposal; **Nadhir: block or warn** |
| L-176 F-1 disposition race | LOW-MEDIUM | compliance | Low-Med | CONFIRMED, `f1_` exit 0 today | HELD 11-24 proposal |
| L-177 F-2 onboard commit-before-screen | LOW | compliance | — | CONFIRMED, `f2_` exit 0 today | HELD 11-25 proposal |
| L-179 HP5 + MS2 refusal wording, MS3 | LOW / INFO | mlro-user | Low | CONFIRMED 11-26/11-28 | HELD (bundle) |
| L-166 DB1 / CS-28 / CR-48 | MEDIUM-HIGH | 5 roles | High | CONFIRMED 11-24 | HELD 11-20 §1; **Nadhir** |
| L-163 CS-27 look-back | HIGH (operational) | compliance, skeptic | carried | post-deploy re-screen **unconfirmed** | **Nadhir** |
| PC1/PC1b, L-174, L-175, L-172/L-171, L-170, L-168, L-167, CS-30, L-164, L-162, L-159, L-161, L-156, L-173, L-169, CR-52/53/54, CS-31, SL2, CR-50/51, HP2 and the older carried set | as 11-28 | | | unchanged (master unchanged) | HELD/carried as 11-28 |

**Adjudication of RS1: LOW-MEDIUM, not Medium.**
- The skeptic rates RS1 Medium because it is the action an MLRO takes to meet the 24-hour duty. That is a fair point, but the facts match SS2. Existing listed names still hit (mlro-user's listed customer kept its alert), and the automatic post-refresh rescreen only runs after a successful refresh.
- So the miss is limited to designations made since the last good refresh, while the dashboard and compliance page already show the breach. I keep the whole bundle at one severity, LOW-MEDIUM.
- **Recommendation: label, don't refuse.** Refusing would block a useful re-screen after a partial refresh, so the proposal adds a warning to the flash and records the stale lists in the audit row.
- The skeptic and I agree that DS1, SS2 (web and mobile), RS1, MS3 and HP5/MS2 should be one work item with one shared helper.

## 4. Combined assessment
1. There has been no application change for six days. The full suite is green on this SHA (QA 3023/2/0, 11-24).
2. Four screening surfaces now give a verdict with no freshness caveat (web `/screen`, mobile `/screen`, `/admin/rescreen`, and onboarding through DS1). They share one root cause and one fix.
3. The UAE PASS callback state binding held up under the red-team's probe.
4. DS1, ST-1, F-1, F-2 and RS1 all reproduce on master (exit 0 today).
5. CS-27 is still the most urgent item. Every item at Medium or above is held for an owner decision.

## 5. Corrections I made
Scratch venv (Python 3, `requirements.txt` only; OCR not exercised), `PYTHONPATH=.`. Branch `routine/2026-11-29-lead` is built on `routine/2026-11-28-lead`, and its app code is identical to master (`git diff --stat origin/master HEAD -- amlkit` was empty). No existing file was edited, no `/system/*` endpoint was called, and there was no network traffic beyond git and pip.
- Owed from 11-28: none.
- New `repro_lead/rs1_rescreen_on_stale_lists_2026_11_29.py`. My first run exited 1 because the route static check matched the docstring word "refreshing". I narrowed it to real calls (`datasets_fresh`, `staleness_report`, `StaleDatasets`, `lists_stale`), and the first run is marked superseded in the evidence file. True exit codes:
  ```
  rs1_rescreen_on_stale_lists_2026_11_29.py exit=0   (rerun; first run exit=1 was the test-check bug above)
  ds1_partial_stale_gate_2026_11_27.py exit=0
  f1_disposition_race_2026_11_24.py exit=0
  f2_onboard_commit_before_screen_2026_11_25.py exit=0
  st1_adhoc_screen_on_stale_lists_2026_11_26.py exit=0
  RS1 rescreen_all on stale lists: {'screened': 1, 'alerts': 0, 'unscreenable': 0}
  RS1 static checks: {'/admin/rescreen route checks freshness': False, 'rescreen_all checks freshness': False}
  ```
- New HELD proposal `scripts/proposals/2026-11-29-lead-rescreen-stale-notice.md` with a flash warning plus `detail={"stale_lists": ...}` on the audit row. I checked `db.audit`'s `detail=` keyword at `db.py:1835-1841`.
- Evidence: `reports/daily/2026-11-29/evidence/lead_checks_2026_11_29_on_f3c8227.txt`. Commit SHA: in the final reply.

## 6. Decisions needed from Nadhir
1. **CS-27 look-back (urgent, carried):** confirm that a refresh plus `rescreen_all` ran after 2026-11-18 14:36 UTC, review its alerts (UN first), and record the window (from at least 2026-10-04).
2. **Exact-name floor (L-166 + L-170):** Option B is recommended, with DB2 in the same PR.
3. **Staleness bundle (DS1 + ST-1/SS2 web+mobile + RS1 + MS3 + HP5/MS2):**
   - Onboarding: I recommend blocking unless every mandatory list (UN + UAE) is fresh.
   - Ad-hoc `/screen` and `/admin/rescreen`: I recommend labelling the result rather than refusing it.
   - All of it should land in one PR.
4. **F-1:** approve the two-line status guard. **F-2:** approve the `onboarding_incomplete` marking.
5. Delisting (L-171/172/174/175) and the rest of the carried list are as on 11-28.

## 7. Next run: carried over
- Owed by the lead: none.
- Still untested by anyone:
  - `/admin/rescreen` over HTTP with a newly added designation on stale vs fresh lists
  - the scheduled rescreen path (`/system/*`, out of bounds for roles)
  - F-1 with two real writers
  - a full render of `_alert_panel.html`
  - whether CI runs `tests/test_entrypoint.py`
  - DS1 over HTTP
  - UAE PASS SOP2/SOP3 linking end to end, the signed-in customer callback, and the UAE PASS rate limit
- If master moves in screening, review, freeze, onboarding or ingest code, re-run `rs1_`, `ds1_`, `st1_`, `f1_`, `f2_` and the earlier lead scripts.
- Landing order (unchanged, with RS1 added to step 5):
  1. CS-27 follow-ups with L-166/L-170 + DB2
  2. L-168 + CR-49
  3. the delisting set with F-1
  4. L-169
  5. the staleness bundle (DS1 + ST-1 + RS1 + HP5 + MS2/MS3)
  6. F-2, EV1+EV4, CR-52 and the rest

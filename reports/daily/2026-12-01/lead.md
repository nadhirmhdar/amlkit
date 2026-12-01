# Lead consolidated report: 2026-12-01

## 1. Headline: AMBER. Master has not changed in eight days. One new MEDIUM finding (RX1, a future-dated transaction permanently extends retention) is CONFIRMED on web, mobile and at function level.
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975` (`git ls-remote`, today), the same SHA as 11-24 to 11-30. No PR has been opened or merged since #468; roles report draft #411 (docs only) was updated. All six role branches were present on the first fetch. Run date 2026-12-01 UTC. This is not a "no change" run, because mlro-user raised RX1, RX2 and RX4.

## 2. Per role
| Role | Job | One-line result | Evidence quality | My confidence |
|---|---|---|---|---|
| code-reviewer | done (no-change shortcut) | GREEN; CR-52/53/54 carried | `ls-remote` | High |
| qa-regression | done (no-change shortcut) | GREEN; the 11-24 run (3023/2/0) still applies | `ls-remote`, `git log`, `gh api` PR list | High |
| red-team | done | UAE PASS 10/min per-IP limit holds on all 4 routes; the single-hop XFF spoof is the known A2 | script + evidence file | High (not re-run) |
| compliance-specialist | done (no-change shortcut) | AMBER unchanged; CS-27 still unconfirmed | `ls-remote`, `gh api` | High |
| mlro-user | done | Retention-extension walk-through: RX1 Medium, RX2 Low-Med, RX3 refuted, RX4 info | driver + JSON log | High (I reproduced RX1/RX2) |
| skeptic | done | RX1 CONFIRMED Medium (function-level repro), RX2 Low-Med, agrees on red-team | file:line + repro | High (I verified both) |

## 3. Consolidated findings
| id | Sev (lead) | Raised by | Skeptic | Lead verdict | Action |
|---|---|---|---|---|---|
| **L-183 RX1** future-dated transaction permanently extends `retention_until` (web + mobile) | **MEDIUM (new)** | mlro-user, skeptic | Medium | **CONFIRMED** on master in three ways: over mobile HTTP (`rx1_` exit 0: 200, 2036-12-01 → 2109-01-01), at function level (skeptic script exit 0), and on web per the mlro-user log. No upper bound at `cases/manager.py:1090`; `recompute_retention` is extend-only (`:148-195`) | HELD `scripts/proposals/2026-12-01-lead-future-dated-transactions.md` |
| **L-184 RX2** transaction on a CLOSED customer accepted silently | **LOW-MEDIUM (new)** | mlro-user, skeptic | Low-Med | **CONFIRMED**: the ownership check at `manager.py:~1094` does not read `status`; my repro's 200 came on a closed customer | HELD, same proposal (warn, don't block) |
| RX1-KYT: a future date moves the amount out of the structuring/velocity windows | LOW (new, lead) | lead | — | **PLAUSIBLE**: windows are anchored on `occurred_at` (`screening/kyt.py:221-228`, `:286-291`). Not tested | Folded into the same proposal; the RX1 fix closes it |
| RX4 no flash when retention extends | INFO | mlro-user | — | CONFIRMED (mlro-user log) | Optional item in the same proposal |
| RX3 retention logic | none | mlro-user, skeptic | REFUTED | REFUTED as a defect | Closed |
| Red-team UAE PASS rate limit | none | red-team, skeptic | REFUTED | REFUTED; A2 (single-hop spoof behind proxy) is known and informational | Closed. Real proxy chain and oversize `state` still untested |
| L-182 RT4 CSV lacks retention columns | LOW | mlro-user, skeptic | Low | CONFIRMED, `rt4_` exit 0 today | HELD 11-30 proposal |
| L-181 RS1 / L-180 DS1 / L-178 ST-1=SS2 | LOW-MEDIUM | several | Medium | CONFIRMED, `rs1_`/`ds1_`/`st1_` exit 0 today | HELD (staleness bundle) |
| L-176 F-1 / L-177 F-2 | LOW-MED / LOW | compliance | — | CONFIRMED, `f1_`/`f2_` exit 0 today | HELD 11-24 / 11-25 proposals |
| L-166 DB1/CS-28/CR-48 | MEDIUM-HIGH | 5 roles | High | CONFIRMED 11-24 | HELD; **Nadhir** |
| L-163 CS-27 look-back | HIGH (operational) | compliance, skeptic | carried | still unconfirmed | **Nadhir** |
| L-179, PC1/PC1b, L-174/175, L-172/171, L-170, L-168, L-167, CS-30, L-164, L-162, L-159, L-161, L-156, L-173, L-169, CR-52/53/54, CS-31, SL2, CR-50/51, HP2 and the older set | as 11-30 | | | unchanged (master unchanged) | HELD / carried |

**Adjudication:**
- **RX1 is MEDIUM.** mlro-user and the skeptic agree, and so do I. The extend-only invariant is deliberate, which makes the missing input bound the only guard. Nothing in the app or `scripts/` can undo a wrong date, so the customer is never considered for purging.
- **RX2 is LOW-MEDIUM, warn rather than block.** I side with the skeptic: late-posted items on a closed relationship can be legitimate.
- **The skeptic's RED headline is carried RED from High items, not from today's findings.** I keep AMBER because nothing new is High and nothing regressed.
- **Duplicates and contradictions:** none. RX1 is related to TX1 (operator-typed AED equivalent), but they are different fields.

## 4. Combined assessment
1. There has been no application change for eight days. The suite is green on this SHA (QA 3023/2/0, 11-24).
2. The new gap is at input validation, not in the retention logic: one typo'd date permanently over-retains a customer and can also slip past KYT windows.
3. UAE PASS has now been probed on state binding (11-29 operator flow, 11-30 customer flow) and the rate limit (today), and all three held.
4. All six carried repros still exit 0 on master.
5. CS-27 and DB1 remain the most urgent items. Every item at Medium or above is held for an owner decision.

## 5. Corrections I made
Scratch venv (Python 3.11.18, `requirements.txt` + `requirements-dev.txt`; OCR not exercised), `PYTHONPATH=.`, `PATH=/usr/local/bin:/usr/bin:/bin`. Branch `routine/2026-12-01-lead` is built on `routine/2026-11-30-lead`. `git diff --stat origin/master -- amlkit` is empty, so no app code differs. No existing file was edited, no `/system/*` endpoint was called, and there was no network traffic beyond git and pip.
- Owed from 11-30: none.
- New `repro_lead/rx1_future_txn_mobile_http_2026_12_01.py`. It drives the mobile HTTP API through TestClient on a scratch DB, closes the customer, then posts a 2099-01-01 transaction. Exit 0 means the defect is present. This covers the "mobile future date: not tested" gap from mlro-user and the "not over HTTP" gap from the skeptic.
- New HELD proposal `scripts/proposals/2026-12-01-lead-future-dated-transactions.md`: a future-date bound inside `record_transaction` (+1 day tolerance), a closed-customer warning flag, an optional retention-extended flash, and the tests to add.
- Output today (also in `reports/daily/2026-12-01/evidence/lead_checks_2026_12_01_on_f3c8227.txt`):
  ```
  status_before_txn=closed http=200 body={"transaction_id":1,"triggered_rules":[]}
  retention_until before=2036-12-01 after=2109-01-01
  rx1_mobile exit=0
  skeptic future_txn_retention.py: retention_until after 2099-01-01 txn: 2109-01-01, exit=0
  rt4_ rs1_ ds1_ f1_ f2_ st1_ : exit=0 (all six)
  ```
- Commit SHA: in the final reply.

## 6. Decisions needed from Nadhir
1. **CS-27 look-back (urgent, carried):** confirm that a refresh plus `rescreen_all` ran after 2026-11-18 14:36 UTC, review its alerts, and record the window (from at least 2026-10-04).
2. **Exact-name floor (L-166 + L-170):** Option B is recommended, with DB2.
3. **RX1/RX2 (new):** approve rejecting transaction dates later than today + 1 day, and a warning (not a block) for transactions on closed customers. Separately, decide whether you want an MLRO-only audited "void transaction" path to correct data that is already wrong.
4. **Staleness bundle, F-1/F-2, RT4:** as on 11-30.

## 7. Next run: carried over
- Owed by the lead: none.
- Still untested:
  - KYT windows with a future-dated transaction (RX1-KYT)
  - retention extension through a finalised STR (web + mobile)
  - a `purge_expired` dry run on seeded expired data
  - `/admin/rescreen` over HTTP on stale vs fresh lists
  - F-1 with two real writers
  - whether CI runs `tests/test_entrypoint.py`
  - DS1 over HTTP
  - UAE PASS SOP2/SOP3 linking end to end, a real proxy chain, oversize `state`
- If master moves in transactions, retention, screening, review, freeze, onboarding, ingest or export code, re-run `rx1_`, `rt4_`, `rs1_`, `ds1_`, `st1_`, `f1_`, `f2_`.
- Landing order:
  1. CS-27 follow-ups with L-166/L-170 + DB2
  2. L-168 + CR-49
  3. the delisting set with F-1
  4. L-169
  5. the staleness bundle
  6. RX1/RX2 (small and self-contained, so it could go earlier)
  7. F-2, EV1+EV4, CR-52, RT4 and the rest

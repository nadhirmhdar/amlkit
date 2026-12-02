# Lead consolidated report: 2026-12-02

## 1. Headline: AMBER. Master has not changed in nine days. Nothing new is above Medium. The one untested RX1 item is now CONFIRMED: a typo'd future year on a cash deposit also silences the structuring rule (RX1-KYT).
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975` (`git ls-remote`, today), the same SHA as 11-24 to 12-01. Newest PR is still #468 (merged 11-23); only draft #411 (docs) was updated. All six role branches were present on the first fetch. Run date 2026-12-02 UTC. This is not a "no change" run, because mlro-user raised RX5 and RX6 and red-team covered a new area.

## 2. Per role
| Role | Job | One-line result | Evidence quality | My confidence |
|---|---|---|---|---|
| code-reviewer | done (no-change shortcut) | GREEN; CR-52/53/54 carried | `ls-remote` | High |
| qa-regression | done (no-change shortcut) | GREEN; the 11-24 run (3023/2/0) still applies | `ls-remote`, `git log`, `gh api` | High |
| red-team | done | UAE PASS operator-SSO linking: 14 cases, no weakness; MFA lock holds | probe script + evidence file | High (read `resolve_uaepass_operator` policy; not re-run) |
| compliance-specialist | done (no-change shortcut) | AMBER unchanged; CS-27 still unconfirmed | `ls-remote`, `gh api` | High |
| mlro-user | done | RX5 (STR finalise extends retention) refuted; RX1/RX2 reproduced on mobile; RX6 info | driver + JSON log | High |
| skeptic | done | Agrees with all of it; RED carried from the High items | file:line, prior repro | High |

## 3. Consolidated findings
| id | Sev (lead) | Raised by | Skeptic | Lead verdict | Action |
|---|---|---|---|---|---|
| **L-183 RX1** future-dated transaction permanently extends retention (web + mobile) | MEDIUM | mlro-user, skeptic | Medium | **CONFIRMED**: `rx1_` exit 0 today; no bound at `cases/manager.py:1089` (`occurred_at = occurred_at or utcnow()`) | HELD `scripts/proposals/2026-12-01-lead-future-dated-transactions.md` |
| **L-185 RX1-KYT** the same typo'd date silences `structuring` (and velocity) | **MEDIUM (new, lead)** | lead (skeptic listed it as untested) | — | **CONFIRMED**: 3 x AED 20,000 cash. With correct dates the third deposit raises `structuring`. With the third dated 2099, no rule fires. Windows are anchored on `occurred_at` (`screening/kyt.py:220-231`, `:285-291`) | HELD, addendum `scripts/proposals/2026-12-02-lead-rx1-kyt-addendum.md`; the RX1 bound fixes it |
| L-184 RX2 transaction on a CLOSED customer accepted silently (now on mobile too) | LOW-MEDIUM | mlro-user, skeptic | Low-Med | CONFIRMED: `rx1_` posts on a closed customer and gets 200 | HELD, same 12-01 proposal (warn, don't block) |
| RX4 mobile transaction response does not show the retention move | LOW | mlro-user, skeptic | Low | CONFIRMED (role log) | Optional item in the 12-01 proposal |
| RX6 mobile close body uses `reason`; web form uses `exit_reason` | INFO | mlro-user | not verified | **CONFIRMED**: `api/mobile.py:784-786` vs `api/routers/customers.py:557`. Two separate APIs with documented schemas, not a defect | Note only; consider documenting the field in the mobile API docs |
| RX5 STR finalise extends retention | none | mlro-user, skeptic | REFUTED | REFUTED (works, audited `retention.extended`) | Closed. Mobile `/reports/{id}/submit` still not driven |
| Red-team UAE PASS SSO linking | none | red-team, skeptic | REFUTED | REFUTED. After linking, sign-in matches on uuid regardless of a later SOP1 downgrade; this is by design and informational | Closed; note for the SSO onboarding checklist |
| L-182 RT4 / L-181 RS1 / L-180 DS1 / L-178 ST-1=SS2 / L-176 F-1 / L-177 F-2 | as 12-01 | several | | CONFIRMED again: `rt4_ rs1_ ds1_ st1_ f1_ f2_` all exit 0 today | HELD (existing proposals) |
| L-166 DB1/CS-28/CR-48 | MEDIUM-HIGH | 5 roles | High | CONFIRMED 11-24 | HELD; **Nadhir** |
| L-163 CS-27 look-back | HIGH (operational) | compliance, skeptic | carried | still unconfirmed | **Nadhir** |
| L-179, PC1/PC1b, L-174/175, L-172/171, L-170, L-168, L-167, CS-30, L-164, L-162, L-159, L-161, L-156, L-173, L-169, CR-52/53/54, CS-31, SL2, CR-50/51, HP2 and the older set | as 12-01 | | | unchanged (master unchanged) | HELD / carried |

**Adjudication:**
- **RX1-KYT is MEDIUM, filed separately from RX1.** It has the same root cause, but the harm is different and arguably worse for a regulator. RX1 over-retains a record. RX1-KYT means a structuring alert that should have fired never does. It does not change the fix, but it raises the RX1 bound in the landing order.
- **The skeptic's RED headline** is carried from the High items. I keep AMBER because nothing new is High and nothing regressed.
- **Duplicates:** the mobile RX1/RX2 from mlro-user and skeptic are the same defect as the 12-01 web findings (one call site, `record_transaction`), not new items.

## 4. Combined assessment
1. There has been no application change for nine days. The suite is green on this SHA (QA 3023/2/0, 11-24).
2. RX1 is the most concrete new risk. One date field with no upper bound both over-retains a customer and can hide structuring. The fix is a few lines in one function.
3. UAE PASS has now been probed on state binding, tenant isolation, rate limit and account linking, with no defect. That surface can drop off the daily rotation.
4. All eight lead repros exit 0 on master.
5. CS-27 and DB1 remain the most urgent items. Every item at Medium or above is held for an owner decision.

## 5. Corrections I made
Scratch venv (Python 3.11.18, `requirements.txt` + `requirements-dev.txt`; OCR not exercised), `PYTHONPATH=.`, `PATH=/usr/local/bin:/usr/bin:/bin`. Branch `routine/2026-12-02-lead` is built on `routine/2026-12-01-lead`. `git diff --stat origin/master -- amlkit` is empty. No existing file was edited, no `/system/*` endpoint was called, and there was no network traffic beyond git and pip.
- Owed from 12-01: none. I took the top untested item (RX1-KYT) instead.
- New `repro_lead/rx1_kyt_future_date_evades_structuring_2026_12_02.py`. It works at function level on a scratch DB. Exit 0 means the defect is present.
- New HELD addendum `scripts/proposals/2026-12-02-lead-rx1-kyt-addendum.md`: the analysis, the test to add alongside the 12-01 bound, and a read-only query the owner can run to find existing future-dated rows.
- New evidence `reports/daily/2026-12-02/evidence/lead_checks_2026_12_02_on_f3c8227.txt`. Output:
  ```
  A_correct ... rules per txn: [[], [], ['structuring']]
  B_2099 third occurred_at: 2099-12-02T03:41:26+00:00 rules per txn: [[], [], []]
  structuring on A (correct date)=True  on B (2099 typo)=False   exit=0
  ds1_ f1_ f2_ rs1_ rt4_ rx1_(mobile HTTP) st1_ : exit=0 (all seven)
  ```
- Commit SHA: in the final reply.

## 6. Decisions needed from Nadhir
1. **CS-27 look-back (urgent, carried):** confirm that a refresh plus `rescreen_all` ran after 2026-11-18 14:36 UTC, review its alerts, and record the window (from at least 2026-10-04).
2. **Exact-name floor (L-166 + L-170):** Option B is recommended, with DB2.
3. **RX1/RX1-KYT/RX2:** approve rejecting `occurred_at` later than today + 1 day, and a warning (not a block) for transactions on closed customers. Also consider running the read-only future-dated-rows query in the addendum against production yourself. Any hit there is a structuring pattern that went unchecked.
4. **Staleness bundle, F-1/F-2, RT4:** as on 11-30.

## 7. Next run: carried over
- Owed by the lead: none.
- Still untested:
  - retention through mobile `/api/v1/reports/{id}/submit`
  - a `purge_expired` dry run on seeded expired data
  - `/admin/rescreen` over HTTP on stale vs fresh lists
  - F-1 with two real writers
  - whether CI runs `tests/test_entrypoint.py`
  - DS1 over HTTP
  - KYT rules on a closed customer (RX2-KYT)
  - UAE PASS with a real proxy chain and an oversize `state`
- If master moves in transactions, retention, screening, review, freeze, onboarding, ingest or export code, re-run all eight `repro_lead/` scripts named in section 5.
- Landing order:
  1. CS-27 follow-ups with L-166/L-170 + DB2
  2. RX1 bound (moved up: small, and it now covers a missed-alert path)
  3. L-168 + CR-49
  4. the delisting set with F-1
  5. L-169
  6. the staleness bundle
  7. F-2, EV1+EV4, CR-52, RT4, RX2/RX4 and the rest

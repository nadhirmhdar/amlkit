# Lead consolidated report: 2026-12-03

## 1. Headline: AMBER. Master unchanged for the tenth day; nothing new above Low. One new Low hardening item is CONFIRMED: the `/unlock/{token}` confirmation page is indexable and puts the live token in its canonical and `og:url` (UL1).
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975` (`git ls-remote`, today), same SHA since 11-24. Newest PR still #468 (merged 11-23); only draft #411 (docs) updated (per QA/compliance/skeptic `gh api`). All six role branches present on first fetch. Run date 2026-12-03 UTC. Not a "no change" run: red-team and mlro-user covered new areas.

## 2. Per role
| Role | Job | One-line result | Evidence quality | My confidence |
|---|---|---|---|---|
| code-reviewer | done (no-change shortcut) | GREEN; CR-52/53/54 carried | `ls-remote` | High |
| qa-regression | done (no-change shortcut) | GREEN; 11-24 run (3023/2/0) still applies | `ls-remote`, `git log`, `gh api` | High |
| red-team | done | Oversize query/cookie/path up to 10 MB: no crash, no XSS; unlock page reflects path (escaped), 2x amplification | probe script + evidence file | High (not re-run by me) |
| compliance-specialist | done (no-change shortcut) | AMBER unchanged; CS-27 still unconfirmed | `ls-remote`, `gh api` | High |
| mlro-user | done | RX7 mobile STR finalise extends retention, 409 on repeat/edit: REFUTED as defect; RX8 info | driver + JSON log | High |
| skeptic | done | Closed red-team's open question: unlock page has no `noindex` (Low); agrees with the rest | file:line | High (I reproduced it) |

## 3. Consolidated findings
| id | Sev (lead) | Raised by | Skeptic | Lead verdict | Action |
|---|---|---|---|---|---|
| **L-186 UL1** `/unlock/{token}` page: no `noindex`, live token in canonical + `og:url`, `/unlock` not in robots.txt | **LOW (new)** | red-team (reflection), skeptic (noindex) | Low | **CONFIRMED**: `ul1_` exit 0 (`noindex=False token_in_canonical=True token_in_og_url=True robots_disallow_unlock=False`). Cause `base.html:9-10` (noindex only `if session`), `auth.py:431` renders `session=None` | HELD `scripts/proposals/2026-12-03-lead-unlock-noindex.md` |
| Red-team oversize input (crash/stall/XSS) | none | red-team | REFUTED | REFUTED (accept role evidence; escaping visible in UL1 repro output path) | Closed; "oversize state" item off the not-checked list |
| Red-team 2x size amplification on unlock path | INFO | red-team | Info | PLAUSIBLE→accepted as info; bounded by proxy/uvicorn header limits (untested) | Subsumed by UL1 fix (dropping path from canonical/og removes the doubling) |
| RX7 mobile `/reports/{id}/submit` retention | none | mlro-user, skeptic | REFUTED | REFUTED (role log: one `retention.extended`, 409 on repeat) | Closed; last untested retention path now driven |
| RX8 mobile finalise response omits new retention date | INFO | mlro-user, skeptic | Info | CONFIRMED (role log); duplicate in kind of RX4 | Fold into RX4 optional item of the 12-01 proposal |
| L-183 RX1 / L-185 RX1-KYT future-dated transaction | MEDIUM | mlro-user, skeptic, lead | Medium | CONFIRMED again: `rx1_` (2036-12-03 → 2109-01-01) and `rx1_kyt_` exit 0 today | HELD 12-01 proposal + 12-02 addendum |
| L-184 RX2 / RX4 | LOW-MED / LOW | mlro-user, skeptic | | unchanged | HELD 12-01 proposal |
| L-182 RT4 / L-181 RS1 / L-180 DS1 / L-178 ST-1=SS2 / L-176 F-1 / L-177 F-2 | as 12-02 | several | | CONFIRMED again: all exit 0 today | HELD (existing proposals) |
| L-166 DB1/CS-28/CR-48 | MEDIUM-HIGH | 5 roles | High | CONFIRMED 11-24 | HELD; **Nadhir** |
| L-163 CS-27 look-back | HIGH (operational) | compliance, skeptic | carried | still unconfirmed | **Nadhir** |
| L-179, PC1/PC1b, L-174/175, L-172/171, L-170, L-168, L-167, CS-30, L-164, L-162, L-159, L-161, L-156, L-173, L-169, CR-52/53/54, CS-31, SL2, CR-50/51, HP2, RX6 and the older set | as 12-02 | | | unchanged (master unchanged) | HELD / carried |

**Adjudication:** UL1 is LOW, agreeing with the skeptic: the GET is read-only, the token is single-use, 30 min, and reaches the index only after a leak. Red-team's "informational" and skeptic's "Low" are the same defect; I file one item. The skeptic's RED headline is carried from the High items; I keep AMBER because nothing new is above Low and nothing regressed. No FIXED-on-master items (no commits since 11-24).

## 4. Combined assessment
1. No application change for ten days; suite green on this SHA (QA 3023/2/0, 11-24).
2. All nine lead repros exit 0 on master, i.e. every held defect is still live.
3. Probing now returns refuted or Low items; retention paths (web + mobile, close/txn/finalise) are fully driven.
4. Value is in landing the held fixes, not more reading of unchanged code.
5. CS-27 and DB1 remain the most urgent; RX1 is the smallest high-value fix.

## 5. Corrections I made
Scratch venv (Python 3.11.18, `requirements.txt` + `requirements-dev.txt`; OCR not exercised), `PYTHONPATH=.`, `PATH=/usr/local/bin:/usr/bin:/bin`. Branch `routine/2026-12-03-lead` built on `routine/2026-12-02-lead`; no existing file edited, no `/system/*` call, no network beyond git and pip.
- Owed from 12-02: none.
- New `repro_lead/ul1_unlock_page_indexable_token_2026_12_03.py` (scratch DB, TestClient, live token via `auth.create_unlock_token`). Exit 0 = defect present.
- New HELD `scripts/proposals/2026-12-03-lead-unlock-noindex.md`: cause, template + robots diff, test to add.
- New evidence `reports/daily/2026-12-03/evidence/lead_checks_2026_12_03_on_f3c8227.txt`. Summary:
  ```
  ds1_ f1_ f2_ rs1_ rt4_ rx1_ rx1_kyt_ st1_ : exit=0 (all eight)
  ul1_: status=200 confirm_page=True noindex=False token_in_canonical=True token_in_og_url=True robots_disallow_unlock=False  exit=0
  ```
- Commit SHA: in the final reply.

## 6. Decisions needed from Nadhir
1. **CS-27 look-back (urgent, carried):** confirm a refresh + `rescreen_all` ran after 2026-11-18 14:36 UTC, review its alerts, record the window (from at least 2026-10-04).
2. **Exact-name floor (L-166 + L-170):** Option B recommended, with DB2.
3. **RX1/RX1-KYT/RX2:** approve rejecting `occurred_at` > today + 1 day and a warning for closed customers; consider running the addendum's read-only future-dated-rows query on production yourself.
4. **UL1 (new, Low):** approve the template/robots change; it can ride with any other PR.
5. Staleness bundle, F-1/F-2, RT4: as 11-30.

## 7. Next run: carried over
- Owed by the lead: none.
- Still untested: `purge_expired` dry run on seeded expired data; `/admin/rescreen` over HTTP on stale vs fresh lists; F-1 with two real writers; whether CI runs `tests/test_entrypoint.py`; DS1 over HTTP; KYT on a closed customer (RX2-KYT); UAE PASS with a real proxy chain; production proxy/uvicorn URL-size limits.
- If master moves in transactions, retention, screening, review, freeze, onboarding, ingest, export or templates, re-run all nine `repro_lead/` scripts.
- Landing order: (1) CS-27 follow-ups with L-166/L-170 + DB2; (2) RX1 bound; (3) L-168 + CR-49; (4) delisting set with F-1; (5) L-169; (6) staleness bundle; (7) F-2, EV1+EV4, CR-52, RT4, RX2/RX4/RX8, UL1 and the rest.

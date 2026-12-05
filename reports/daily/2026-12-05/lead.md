# Lead consolidated report: 2026-12-05

## 1. Headline: AMBER. Master unchanged for the twelfth day; new L-188 NT1 (MEDIUM-HIGH, CONFIRMED): an exact name + identical DOB sanctions hit is silently dropped when the customer's nationality differs from the listed country.
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975` (`git ls-remote`, today), same since 11-24. Newest PR #468 (merged 11-23); only draft #411 (docs) updated (per QA/compliance `gh api`). All six role branches present on first fetch. Run date 2026-12-05 UTC. Not a "no change" run: mlro-user raised NT1, red-team raised VE1.

## 2. Per role
| Role | Job | One-line result | Evidence quality | My confidence |
|---|---|---|---|---|
| code-reviewer | done (no-change shortcut) | GREEN; CR-52/53/54 carried | `ls-remote` | High |
| qa-regression | done (no-change shortcut) | GREEN; 11-24 full run (3023/2/0) still applies | `ls-remote`, `git log`, `gh api` | High |
| red-team | done (source read only, no venv) | VE1: `GET /verify-email` consumes token + mints session; `/setup` GET and canonical leak REFUTED | file reads, no command output | High for VE1 (I reproduced by AST read) |
| compliance-specialist | done (no-change shortcut) | AMBER unchanged; CS-27 still unconfirmed | `ls-remote`, `gh api` | High |
| mlro-user | done | NT1 (High) country mismatch drops exact hit; audit view/export AU1 fine; AU2 low; AU3 not checked | driver + JSON logs + 4 `/screen` HTML dumps | High |
| skeptic | done | NT1 CONFIRMED at scorer level, mechanism corrected (penalty, not filter), Medium-High; VE1 Low-Medium | scorer run in venv, file:line | High |

## 3. Consolidated findings
| id | Sev (lead) | Raised by | Skeptic | Lead verdict | Action |
|---|---|---|---|---|---|
| **L-188 NT1** `scorer.py:29` `P_COUNTRY_MISMATCH=-0.20` (applied `:301-305`) takes an exact name (1.00) to 0.80 < `DEFAULT_THRESHOLD` 0.85 (`:63`); DOB match gives no credit; no review band | **MEDIUM-HIGH (new)** | mlro-user (High), skeptic (Med-High) | Medium-High | **CONFIRMED**: `nt1_` exit 0 (`['AE'] score=0.80 hit=False`, also US, AE+GB) | HELD `scripts/proposals/2026-12-05-lead-nt1-country-floor.md` (= 11-20 Option B + tests); **Nadhir** |
| NT2 real listings carry several countries (reduces NT1 reach) | n/a | mlro-user, skeptic | PLAUSIBLE | PLAUSIBLE (`_countries_contradict` false on any overlap, `scorer.py:239`) | needs data; not production |
| **L-189 VE1** `GET /verify-email` (`auth.py:369-408`) consumes token, writes 2 audit rows, creates session on GET; scanners burn link | **LOW-MEDIUM (new)** | red-team, skeptic | Low-Medium | **CONFIRMED**: `ve1_` exit 0 (`side_effect_calls=['consume_email_verify_token','create_session']`, line 371) | HELD `scripts/proposals/2026-12-05-verify-email-get.md` (red-team branch) |
| `/setup` GET side effects; `?token=` in canonical | none | red-team | REFUTED | REFUTED (role reading; agree) | Closed |
| AU1 audit access/redaction/formula escaping | none | mlro-user | REFUTED | REFUTED (role log) | Closed |
| AU2 audit page no filter/pager; AU3 operator-name escaping | LOW / unchecked | mlro-user | low / not confirmed | PLAUSIBLE | carried |
| L-187 CH1 changelog stale | LOW-MEDIUM | mlro-user, skeptic | Low-Med | CONFIRMED (`ch1_` exit 0 today) | HELD 12-04 |
| L-166 DB1/CS-28/CR-48, L-170 GEN1 | MEDIUM-HIGH / MEDIUM | 5 roles | High | CONFIRMED 11-24 | HELD 11-20 §1 / 11-21 §5; **Nadhir** |
| L-163 CS-27 look-back | HIGH (operational) | compliance, skeptic | carried | unconfirmed | **Nadhir** |
| L-183/L-185 RX1, RX1-KYT | MEDIUM | | Medium | CONFIRMED 12-03 | HELD 12-01 + 12-02 |
| L-186 UL1, L-184 RX2/RX4/RX8, L-182 RT4, L-181 RS1, L-180 DS1, L-178 ST-1=SS2, L-176 F-1, L-177 F-2 and the older carried set (L-179, PC1/PC1b, L-174/175, L-172/171, L-168, L-167, CS-30, L-164, L-162, L-159, L-161, L-156, L-173, L-169, CR-52/53/54, CS-31, SL2, CR-50/51, HP2, RX6) | as 12-04 | | | unchanged (master unchanged) | HELD / carried |

**Adjudication:** NT1 at MEDIUM-HIGH, siding with the skeptic over mlro-user's High: it is a -0.20 penalty, not a filter, and multi-country listings (NT2) and unresolvable values withhold it. But it is the most reachable member of the L-166/L-170 class in a UAE book (expat or dual nationals vs a single listed nationality), and the failure is silent ("low", no alert). It is not new code; it has existed since the penalty shipped and the 11-20 Option B already covers it, so it raises the priority of that decision rather than creating a new design. VE1 at LOW-MEDIUM (both roles agree): link burn and a spurious login audit row; session hand-off is no worse than link possession. Red-team's VE1 noindex note overlaps UL1. No FIXED-on-master items (no commits since 11-24).

## 4. Combined assessment
1. No application change for twelve days; suite green on this SHA (QA 3023/2/0, 11-24).
2. NT1 is now the third confirmed way (DOB L-166, gender L-170, country L-188) a soft attribute silences an exact sanctions name; one floor (Option B) closes all three.
3. Those customers screened with mismatched nationality need a rescreen after the fix: folds into CS-27.
4. VE1 is a cheap auth hygiene fix modelled on the existing `/unlock/{token}` GET/POST split.
5. Priorities unchanged in order but sharper: CS-27 + Option B (L-166/L-170/L-188), then RX1.

## 5. Corrections I made
Branch `routine/2026-12-05-lead` built on `routine/2026-12-04-lead`; new files only, no `/system/*`, no network beyond git and PyPI for the scratch venv (rapidfuzz, pyyaml only; no OCR deps, OCR not tested).
- Owed from 12-04: none.
- New `repro_lead/nt1_country_mismatch_silences_exact_name_dob_2026_12_05.py` (scorer only; exit 0 = defect present).
- New `repro_lead/ve1_verify_email_get_consumes_token_2026_12_05.py` (AST source read; exit 0 = defect present).
- New HELD `scripts/proposals/2026-12-05-lead-nt1-country-floor.md` (evidence, Option B diff against current lines 320-324, tests to add).
- Evidence `reports/daily/2026-12-05/evidence/lead_checks_2026_12_05_on_f3c8227.txt`:
  ```
  query_countries=['IR'] score=1.00 hit=True adj={}
  query_countries=['AE'] score=0.80 hit=False adj={'country_mismatch': -0.2}
  query_countries=['US'] score=0.80 hit=False adj={'country_mismatch': -0.2}
  threshold=0.85 silenced=[['AE'], ['US'], ['AE', 'GB']]   exit=0
  GET /verify-email handler=verify_email line=371 side_effect_calls=['consume_email_verify_token', 'create_session']   exit=0
  ch1_: newest_changelog_entry=2026-11-01 screening_commits_after_entry=6   exit=0
  ```
- The other nine earlier `repro_lead/` scripts were not re-run (need the full app venv; master identical to 12-03 when all exited 0).
- Commit SHA: in the final reply.

## 6. Decisions needed from Nadhir
1. **CS-27 look-back (urgent, carried):** confirm a refresh + `rescreen_all` ran after 2026-11-18 14:36 UTC; record the window.
2. **Exact-name floor, Option B (now L-166 + L-170 + L-188 NT1):** approve the floor in `2026-12-05-lead-nt1-country-floor.md`; it adds alerts for exact common names with a different nationality (volume unknown, NT2). Then rescreen as part of CS-27.
3. **VE1 (new):** approve GET-renders/POST-consumes for `/verify-email`, as `/unlock/{token}`.
4. CH1 changelog entries; RX1/RX1-KYT/RX2 bound; UL1, staleness bundle, F-1/F-2, RT4: as 12-04.

## 7. Next run: carried over
- Owed by the lead: none. If master moves, rebuild the venv and re-run all twelve `repro_lead/` scripts (ch1_, ve1_ need only git/python; nt1_ needs rapidfuzz + pyyaml).
- Still untested: NT1 end-to-end on a real multi-country listing (NT2, local copy of a real list only); mobile `/api/v1/auth/verify-email`; AU3; `purge_expired` dry run on seeded expired data; `/admin/rescreen` over HTTP on stale vs fresh lists; F-1 with two real writers; whether CI runs `tests/test_entrypoint.py`; DS1 over HTTP; RX2-KYT; UAE PASS with a real proxy chain; production proxy/uvicorn URL-size limits.
- Landing order: (1) CS-27 follow-ups + Option B floor (L-166/L-170/L-188) + DB2 + CH1 entries; (2) RX1 bound; (3) L-168 + CR-49; (4) delisting set with F-1; (5) L-169; (6) staleness bundle; (7) VE1 + UL1 together, F-2, EV1+EV4, CR-52, RT4, RX2/RX4/RX8 and the rest.

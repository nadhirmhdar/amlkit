# Lead consolidated report: 2026-12-06

## 1. Headline: AMBER. Master unchanged for the thirteenth day; new L-190 PO1 (LOW-MEDIUM, CONFIRMED): one same-title upload under the wrong category makes the AML policy show as "Archived", plus PO6 (LOW, CONFIRMED): a version-number race in the same function.
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975` (`git ls-remote`, today), same since 11-24. Newest PR is still #468 (merged 11-23). The only PR updated since then is draft #411 (docs only, per compliance `gh api`). All six role branches were present on the first fetch. Run date 2026-12-06 UTC. This is not a "no change" run: mlro-user raised PO1 to PO4 and the skeptic raised PO6.

## 2. Per role
| Role | Job | One-line result | Evidence quality | My confidence |
|---|---|---|---|---|
| code-reviewer | done (no-change shortcut) | GREEN; CR-52/53/54 carried | `ls-remote` | High |
| qa-regression | done (no-change shortcut) | GREEN; 11-24 full run (3023/2/0) still applies | `ls-remote`, `git log`, `gh api` | High |
| red-team | done (source read, nothing executed) | Mobile `POST /api/v1/auth/verify-email` is not the VE1 pattern (POST JSON, MFA-locked, audited); VE1 web stays open | file reads only | Medium-High (agrees with skeptic; I did not re-read) |
| compliance-specialist | done (no-change shortcut) | AMBER unchanged; CS-27 still unconfirmed | `ls-remote`, `gh api` | High |
| mlro-user | done | Policies page: PO1 (Medium), PO2 (Plausible, Medium), PO3/PO4 (Low), PO5 refuted | driver + `log_policy06.json` + page HTML | High |
| skeptic | done (source read) | PO1 confirmed but Low; PO2 a product gap; new PO6 race | file:line, no run | High (I ran both) |

## 3. Consolidated findings
| id | Sev (lead) | Raised by | Skeptic | Lead verdict | Action |
|---|---|---|---|---|---|
| **L-190 PO1**: `upload_policy` versions on `(org_id,title)` only (`manager.py:2953-2960`); `list_policies` marks the first row per title current (`:2871-2885`); a same-title upload under another category supersedes the AML policy. The `?category=` view then disagrees and still shows the old v2 as current | **LOW-MEDIUM (new)** | mlro-user (Med), skeptic (Low) | Low | **CONFIRMED**: `po1_po6_` exit 0 (`current(all)=[(3,'Other')] current(category=AML_Policy)=[(2,'AML_Policy')]`) | HELD `scripts/proposals/2026-12-06-lead-po1-po6-policy-versioning.md` |
| **L-191 PO6**: `SELECT MAX(version)` runs before the deferred BEGIN, and there is no `UNIQUE(org_id,title,version)` (`db.py:821-832`) | **LOW (new)** | skeptic | Low | **CONFIRMED**: interleaved uploads gave `[(1,'mlro2'),(1,'mlro1')]`, no error | same HELD proposal (`BEGIN IMMEDIATE`) |
| PO2: no approver, effective date or next-review date on policies | LOW-MEDIUM (product gap) | mlro-user, skeptic | Plausible | PLAUSIBLE (schema confirmed `db.py:821-831`; regulatory expectation unverified, no corpus) | **Nadhir** |
| PO3: raw 404 JSON / bare 422; PO4: no title length limit, no supersede path | LOW | mlro-user, skeptic | Confirmed Low | PLAUSIBLE (role log; not re-run) | carried |
| PO5: policy security controls | none | mlro-user | Refuted | REFUTED (role log) | Closed |
| Mobile verify-email as VE1 | none | red-team | Refuted | REFUTED (agree) | Closed |
| L-188 NT1: country penalty silences an exact name + DOB | MEDIUM-HIGH | mlro-user, skeptic | Med-High | CONFIRMED (`nt1_` exit 0 today) | HELD 12-05; **Nadhir** |
| L-189 VE1: `GET /verify-email` consumes the token | LOW-MEDIUM | red-team, skeptic | Low-Med | CONFIRMED (`ve1_` exit 0 today) | HELD 12-05 |
| L-166 DB1/CS-28/CR-48, L-170 GEN1 | MEDIUM-HIGH / MEDIUM | 5 roles | High | CONFIRMED 11-24 | HELD 11-20 §1 / 11-21 §5; **Nadhir** |
| L-163 CS-27: look-back | HIGH (operational) | compliance, skeptic | carried | unconfirmed | **Nadhir** |
| L-183/L-185 RX1, RX1-KYT; L-176 F-1; L-177 F-2; L-180 DS1; L-181 RS1; L-178 ST-1; L-182 RT4; L-186 UL1; L-187 CH1 | as 12-05 | | | CONFIRMED again today (all exit 0, evidence file) | HELD as before |
| L-184 RX2/RX4/RX8 and the older carried set (L-179, PC1/PC1b, L-174/175, L-172/171, L-168, L-167, CS-30, L-164, L-162, L-159, L-161, L-156, L-173, L-169, CR-52/53/54, CS-31, SL2, CR-50/51, HP2, RX6, AU2, AU3, NT2) | as 12-05 | | | unchanged (master unchanged) | HELD / carried |

**Adjudication:** I rate PO1 LOW-MEDIUM, between mlro-user (Medium) and the skeptic (Low). The skeptic is right that nothing is lost: "Archived" is only a display state, and every row stays listed, downloadable and audited. But mlro-user's point stands, and my run adds that the category-filtered view shows a different "current" policy from the main view. That leaves the record of which AML policy is in force ambiguous to an inspector, and that is the one fact this page exists to show. PO6 is LOW: it needs two concurrent same-title uploads. It is in the same check-then-act family as F-1, and the same proposal fixes it. PO2 is a product decision, not a defect. Nothing was FIXED on master (no commits since 11-24).

## 4. Combined assessment
1. No application change for thirteen days. The suite is green on this SHA (QA 3023/2/0, 11-24), and all 13 lead repros still reproduce today.
2. The new policy-library findings are low severity next to the screening class (L-166/L-170/L-188). They do not change the priority order.
3. PO1 + PO6 share one small, held change (refuse a category change, plus `BEGIN IMMEDIATE`).
4. PO2 (approval and review metadata) is the only new item that needs a product decision.
5. Priorities are unchanged: CS-27 + Option B floor first, then RX1.

## 5. Corrections I made
Branch `routine/2026-12-06-lead` is built on `routine/2026-12-05-lead`. `amlkit/` and `tests/` are identical to master (`git diff --stat origin/master HEAD -- amlkit tests` is empty). I created new files only. No `/system/*`, no production calls, and no network beyond git and PyPI for the scratch venv. Without passporteye, OCR was not tested.
- Owed from 12-05: none.
- New `repro_lead/po1_po6_policy_versioning_2026_12_06.py`: temp SQLite with storage stubbed; exit 0 = defect present.
- New HELD `scripts/proposals/2026-12-06-lead-po1-po6-policy-versioning.md`: cause, diff and tests. I checked locally that `BEGIN IMMEDIATE` inside `with conn:` commits correctly under the default isolation level (`ok False (1,)`).
- Evidence `reports/daily/2026-12-06/evidence/lead_checks_2026_12_06_on_f3c8227.txt`: all 13 `repro_lead/` scripts exit 0, including the nine that needed the full venv and were not re-run on 12-05:
  ```
  f1_ exit=0 :: F1 confirmed true_positive overwritten to false_positive with live freeze obligation=True
  nt1_ exit=0 :: threshold=0.85 silenced=[['AE'], ['US'], ['AE', 'GB']]
  po1_po6_ exit=0 :: PO1_reproduced=True PO6_reproduced=True
  rx1_kyt_ exit=0 :: structuring on A (correct date)=True  on B (2099 typo)=False
  ve1_ exit=0 :: GET /verify-email ... side_effect_calls=['consume_email_verify_token', 'create_session']
  ```
- Commit SHA: in the final reply.

## 6. Decisions needed from Nadhir
1. **CS-27 look-back (urgent, carried):** confirm that a refresh + `rescreen_all` ran after 2026-11-18 14:36 UTC, and record the window.
2. **Exact-name floor, Option B (L-166 + L-170 + L-188):** approve `2026-12-05-lead-nt1-country-floor.md`, then rescreen as part of CS-27.
3. **PO1/PO6 (new):** approve the refusal of a same-title upload under a different category, plus `BEGIN IMMEDIATE`, or choose the (title, category) keying alternative.
4. **PO2 (new):** should policies record approver, effective date and next-review date in groAML, or does that stay in the firm's own records?
5. VE1, CH1 entries, RX1/RX1-KYT/RX2 bound, UL1, staleness bundle, F-1/F-2, RT4: as 12-05.

## 7. Next run: carried over
- Owed by the lead: none. If master moves, rebuild the venv (`requirements.txt` + `requirements-dev.txt`) and re-run all 13 `repro_lead/` scripts with `PYTHONPATH=.`.
- Still untested: PO1 over HTTP with the DOCX path and the upload rate limit; mobile policy endpoints; whether production already holds duplicate policy versions (PO6 query in the proposal; owner-run only); NT1 on a real multi-country listing (NT2); AU3; `purge_expired` dry run on seeded expired data; `/admin/rescreen` over HTTP; F-1 with two real writers; `tests/test_entrypoint.py` on a clean runner (fails under the `rm` guard shim, per code-reviewer and QA); UAE PASS with a real proxy chain; production proxy/uvicorn URL-size limits.
- Landing order: (1) CS-27 follow-ups + Option B floor + DB2 + CH1 entries; (2) RX1 bound; (3) L-168 + CR-49; (4) delisting set with F-1; (5) L-169; (6) staleness bundle; (7) VE1 + UL1 together, PO1/PO6, F-2, EV1+EV4, CR-52, RT4, RX2/RX4/RX8 and the rest.

# Lead consolidated report: 2026-12-18

## 1. Headline: RED (carried). FZ1 is still the open HIGH item. Nothing new reaches HIGH today. The new findings are the signature and case-note integrity gaps (SG1–SG4), all LOW to LOW-MEDIUM, and I confirmed them at runtime.
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975` (`git ls-remote`, 2026-12-18). It has not changed in 25 days (`git log --oneline -3 origin/master` shows #468 at the top), and the newest PR is still #468. Draft #411 (docs only) was updated at 00:47 UTC; I did not review it. All six role branches were there on the first fetch. This is not a no-change run, because mlro-user raised new findings (SG1–SG6).

## 2. Per role
| Role | Job | One-line result | Evidence quality | My confidence |
|---|---|---|---|---|
| code-reviewer | done (no-change shortcut) | GREEN; CR set carried | `ls-remote`, PR refs | High |
| qa-regression | done (no-change shortcut) | GREEN; the 11-24 run (3023 passed, 2 skipped) still applies | `ls-remote`, `git log`, `gh api` | High |
| red-team | done (schema probe `probe_cascade_map.py`) | FG4 is "wider": it also takes `alert_reviews`, and SET NULLs freeze and report links | schema map, no runtime delete | High on the facts; **not new** (see 3) |
| compliance-specialist | done (no-change shortcut) | AMBER unchanged; CS-27 look-back still unconfirmed | `ls-remote`, `gh api` | High |
| mlro-user | done (driver `sig18`, mobile notes and signatures) | SG1/SG2 rated Medium, SG3/SG4 Low, SG5 PLAUSIBLE, SG6 refuted | JSON step log | High on the facts; SG1 and SG2 are rated too high |
| skeptic | done (source read, no run) | FG4 Medium (agrees); SG1 L-M; SG2 partly refuted, Low; SG3/SG4 Low | file:line | High; my runtime check matches, with one correction (see 3) |

## 3. Consolidated findings
| id | Sev (lead) | Raised by | Skeptic | Lead verdict | Action |
|---|---|---|---|---|---|
| L-202 FZ1: an escalated sanctions alert creates no freeze obligation | **HIGH** | (carried) | Med-High | CONFIRMED; re-run today, exit 0 | HELD `2026-12-11-lead-fz1-escalated-freeze.md`; **Nadhir** |
| **L-224 SG2 (new)**: `signatures` and `case_notes` have no append-only trigger; the stored hash is never checked; a case-note edit leaves no trace | **LOW-MEDIUM** | mlro-user (Med) | partly refuted, Low | **CONFIRMED at runtime** (new lead repro: no triggers, both UPDATEs succeed, stored hash ≠ recompute). The skeptic's mitigation holds **for signatures only** (audit row keeps the original `content_hash`, `manager.py:1240-1243`). It **does not hold for case notes**: `case_note.add` audits only `note_id` (`manager.py:1276-1277`), so an edited note cannot be detected. This needs DB access in every case | HELD `scripts/proposals/2026-12-18-lead-signature-note-integrity.md` (options A and B) |
| L-225 SG1 (new): signer name and role are typed by the operator and are not checked against the customer | **LOW-MEDIUM** (policy) | mlro-user (Med) | CONFIRMED L-M | CONFIRMED at runtime (signer "Somebody Else", role `customer`, accepted; `signed_by` = operator). The docstring (`manager.py:1205-1208`) says it is an acknowledgment, not a legal e-signature, so this is a design choice | Same proposal, option C; **Nadhir** |
| L-226 SG3, SG4 (new): duplicate signature with no warning; free-text role; no cap on note length | LOW / nit | mlro-user | CONFIRMED Low | CONFIRMED (mlro-user log; `record_signature` has no checks for these) | Same proposal, option D |
| SG5 | none yet | mlro-user | PLAUSIBLE | PLAUSIBLE. The notes tab was not checked | Untested |
| SG6 | none | mlro-user | refuted | REFUTED: tenant checks (`manager.py:1224-1228`, `:1266-1270`), blank-note refusal and audit rows all hold | Closed |
| L-210 delisting cascade ("FG4 scope", red-team) | **MEDIUM** (kept) | skeptic and lead (12-14), red-team (12-17, 12-18) | CONFIRMED Medium | **Duplicate, already runtime-proven.** Red-team lists the runtime case with reviews, a freeze and a report as "not exercised". The 12-14 lead repro does exactly that. Re-run today: `alerts 1 → 0, alert_reviews 2 → 0, freeze.alert_id 1 → None, report.alert_id 1 → None` | HELD `2026-12-14-lead-delist-keeps-alert-records.md` and `2026-12-12-freshness-gate.md`: one item |
| L-220 DC1, L-221 DC2, L-222 DC4, L-223 DC3/5/6 | as 12-17 | (carried) | as before | CONFIRMED; the DC1 repro exits 0 today | HELD `2026-12-17-lead-document-access-audit.md` |
| RS1, L-215 SC1, L-216 KY2, L-217 KY3, L-218 KY1, L-219 KY4, L-205, L-180 DS1/FG1, L-213 RA1, L-214 RA2, L-211/212 LV1/LV2, F-1, AI1/AI2, NT1, RX1, ED3/ED5, CAL, PO1/PO6, CH1, CO2, BO1, UL1, VE1, RT4, F2, ST1, FG2 | as 12-17 | (carried) | as before | CONFIRMED; all earlier `repro_lead/` scripts exit 0 today | HELD / carried |
| L-163 CS-27 look-back, DB1/CS-28, L-166, L-170, L-181 SS2, L-203/204 FZ2/FZ3, MB1 residual, and the rest | as 12-17 | | | unchanged (master unchanged) | carried |

FIXED on master since the last report: none.

**Adjudication**
- **SG2 is LOW-MEDIUM, between mlro-user (Medium) and the skeptic (Low).** For signatures I agree with the skeptic: the audit row still holds the original hash, so an edit can be detected. But that mitigation does not cover case notes, whose audit row has no body or hash. A note is investigative narrative, which supervisors and the FIU may rely on. Every path needs DB access, so it is not Medium. The fix is cheap: an UPDATE-only trigger and one audit field.
- **SG1 is LOW-MEDIUM and a policy question.** The record honestly names the operator (`signed_by`), and the code says it is not an e-signature. What is missing is any "signed on behalf of, evidence attached" field.
- **FG4 scope is not new.** I count no new finding, as on 12-17.
- **mlro-user over-rated for the third run in a row** (12-16, 12-17, 12-18): both findings rated Medium come out as LOW-MEDIUM after adjudication. The facts are good each time.

## 4. Combined assessment
1. Tier 1 is unchanged: FZ1 and the CS-27 look-back. Master has been frozen for 25 days. `scripts/proposals/` now holds 24 lead proposal files, all unlanded.
2. The freshness cluster is next: DS1, ST1, SC1, RS1, L-205, L-210/FG4 and SS2.
3. The record-integrity bundle is cheap and has no behaviour risk: DC1 (one audit call), SG2 options A and B (one trigger and one audit field).
4. Disposition integrity (F-1 and KY2/KY3) and the operator lifecycle (RA1, RA2, LV1, LV2) are next.
5. Evidence is good: the new SG claims and red-team's cascade claim were both re-run today, and the results match the roles' reports.

## 5. Corrections I made
Branch `routine/2026-12-18-lead`, built on `routine/2026-12-17-lead`. I only added new files and did not change the `amlkit/` tree. No `/system/*` calls, no production calls, no secrets, synthetic data only. The scratch venv was built from `requirements.txt` and `requirements-dev.txt`. OCR was not relevant, so I did not install passporteye.
- Owed from 12-17: none.
- New `repro_lead/sg2_signature_row_mutable_2026_12_18.py` exits 0. Output:
  ```
  SG1 signer_name: Somebody Else | role: customer | signed_by: mona@sg2.test | customer full_name: Khalid Rahman
  triggers on signatures/case_notes: []
  after UPDATE: statement='I waive all checks.' note='Edited note'
  stored hash == recompute: False | audit hash == stored hash: True
  SG1_reproduced=True SG2_reproduced=True audit_mitigation_holds=True
  ```
- New HELD `scripts/proposals/2026-12-18-lead-signature-note-integrity.md`:
  - A: UPDATE-only triggers. DELETE stays allowed so the retention purge cascade still works. `grep` finds no `UPDATE signatures` or `UPDATE case_notes` in `amlkit/`;
  - B: `body_sha256` in the `case_note.add` audit detail;
  - C and D: policy options and nits;
  - the test to add.
- Re-runs on `f3c8227`, saved in `reports/daily/2026-12-18/evidence/lead_on_f3c8227.txt`: `exit0_count=25 of 25` `repro_lead/` scripts. The L-210 output is quoted in 3.
- Commit SHA: in the final reply.

## 6. Decisions needed from Nadhir
1. **FZ1 (urgent, carried):** approve option 1 or option 2. Run the read-only production check for escalated UN/EOCN alerts.
2. **CS-27 look-back (carried):** confirm that a refresh and `rescreen_all` ran after 2026-11-18 14:36 UTC.
3. **Freshness cluster (carried):** DS1 + L-205 + L-210 + SC1 + RS1.
4. **Record integrity (new and carried):**
   - approve the DC1 audit diff;
   - approve SG2 options A and B;
   - SG1: do you want a "signed on behalf of, evidence" field, or a "typed by" label?
   - DC2 and DC4 (carried).
5. **Disposition integrity and KYT policy (carried):** F-1 + KY2/KY3; KY1; KY4.
6. **Operator lifecycle (carried):** RA1 option A together with LV1/LV2.

## 7. Next run: carried over
- **Owed by the lead:** none.
  - If master moves, rebuild the venv and re-run all 25 `repro_lead/` scripts with `PYTHONPATH=.` and `PATH=/usr/local/bin:/usr/bin:/bin`.
- **Untested:**
  - SG5: the notes tab on the web case file;
  - whether any code path UPDATEs `documents` (check before SG2 option A covers it);
  - real client IP capture behind the proxy (`AMLKIT_BEHIND_PROXY`);
  - SC1 on periodic-review output;
  - the web KYT alert page;
  - KYT → STR end to end;
  - reactivating an MLRO (MFA state);
  - the freeze page's display after delisting;
  - production alert loss from delisting;
  - partial parses of real EOCN/UN pages;
  - Gemini output;
  - escalated UN/EOCN alerts in production;
  - documents in GCS.
- **Landing order:**
  1. FZ1 and CS-27;
  2. freshness cluster;
  3. disposition integrity;
  4. record-integrity bundle (DC1 + SG2 A/B);
  5. Option B floor;
  6. AI audit row and switch;
  7. RX1;
  8. ED3 with F-2;
  9. operator lifecycle.

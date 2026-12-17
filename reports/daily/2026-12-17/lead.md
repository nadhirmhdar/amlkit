# Lead consolidated report: 2026-12-17

## 1. Headline: RED (carried). FZ1 is still the open HIGH item. Nothing new reaches HIGH today. The one new defect is that customer document downloads leave no audit row (DC1). I confirmed it at runtime.
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975` (`git ls-remote`, 2026-12-17). It has not changed in 24 days (`git log f3c8227..origin/master` is empty), and the newest PR is still #468. Draft #411 (docs only) was updated at 00:47 UTC; I did not review it. All six role branches were there on the first fetch. This is not a no-change run, because mlro-user raised new findings (DC1–DC6).

## 2. Per role
| Role | Job | One-line result | Evidence quality | My confidence |
|---|---|---|---|---|
| code-reviewer | done (no-change shortcut) | GREEN; CR set carried | `ls-remote`, PR refs | High |
| qa-regression | done (no-change shortcut) | GREEN; the 11-24 run (3023 passed, 2 skipped) still applies | `ls-remote`, `git log`, `gh api` | High |
| red-team | done (probe `probe_rescreen_stale.py`) | RS1 extended to "no list loaded"; "FG4", where decided alerts are deleted on delisting | runtime; **I re-ran it and got identical output** | High on the facts. FG4 is a duplicate of L-210 (see 3) |
| compliance-specialist | done (no-change shortcut) | AMBER unchanged; CS-27 look-back still unconfirmed | `ls-remote`, `gh api` | High |
| mlro-user | done (driver `doc17`, mobile documents) | DC1–DC6: DC1 and DC2 rated Medium, the rest Low; DC7 refuted | JSON step log, HTML evidence | High on the facts; DC1 and DC2 are rated one notch too high |
| skeptic | done (source read, no run) | FG4 Medium (duplicate of the 12-14 cascade item); DC1 M-L; DC2 L-M; DC4 PLAUSIBLE | file:line | High; my runtime check matches |

## 3. Consolidated findings
| id | Sev (lead) | Raised by | Skeptic | Lead verdict | Action |
|---|---|---|---|---|---|
| L-202 FZ1: an escalated sanctions alert creates no freeze obligation | **HIGH** | (carried) | Med-High | CONFIRMED; re-run today, exit 0 | HELD `2026-12-11-lead-fz1-escalated-freeze.md`; **Nadhir** |
| **L-220 DC1 (new)**: downloading a customer document (mobile `GET /api/v1/customers/{id}/documents/{doc_id}`) writes no audit row. Upload is audited | **LOW-MEDIUM** | mlro-user (Med) | CONFIRMED M-L | **CONFIRMED at runtime** (new lead repro: audit rows 7 → 7 across a 200 download). Cause: `mobile.py:1280-1299`, with no `audit()` call; upload audits at `:1265`. No web document route exists | HELD `scripts/proposals/2026-12-17-lead-document-access-audit.md` (ready-to-land diff and test) |
| L-221 DC2 (new): there is no "superseded" marker, and the document list has no uploader or size | LOW-MEDIUM | mlro-user (Med) | CONFIRMED L-M | CONFIRMED by reading (only upload, list and download routes). Not deleting is correct for retention | Same proposal, option; **Nadhir** |
| L-222 DC4 (new): a document can be uploaded after the customer is closed | LOW (policy) | mlro-user (Low) | PLAUSIBLE | **CONFIRMED at runtime** (same repro: `closed` → upload 200). It is audited, so it is not silent | Same proposal; **Nadhir** (accept and flag, or refuse) |
| L-223 DC3, DC5, DC6 (new): `doc_type` is free text; no duplicate warning; the file-type error message | LOW / nit | mlro-user | CONFIRMED Low | CONFIRMED (DC3 `mobile.py:1258-1260`). Stored XSS is unlikely because Jinja autoescapes and no web page renders it | Same proposal, options |
| DC7 | none | mlro-user | refuted | REFUTED. The type, size, nosniff, attachment and tenant checks all hold | Closed |
| L-210 delisting cascade, now also raised as "FG4" by red-team | **MEDIUM** (kept) | skeptic and lead (12-14), red-team (12-17) | CONFIRMED Medium | **Duplicate.** Lead confirmed it at runtime on 12-14 (alerts and alert_reviews deleted, freeze and report `alert_id` set to NULL). Today's probe re-confirms it for a `true_positive` alert (1 → 0) | HELD `2026-12-14-lead-delist-keeps-alert-records.md`. Red-team also added it to `2026-12-12-freshness-gate.md`: one item |
| RS1, now including "no list loaded" | **LOW-MEDIUM** (kept) | red-team, skeptic | CONFIRMED L-M | CONFIRMED at runtime (re-ran: no datasets gives `screened=1, alerts=0`, with `datasets_used='[]'` stored but not shown) | HELD in `2026-12-12-freshness-gate.md` (SC1/RS1); freshness cluster |
| L-215 SC1, L-216 KY2, L-217 KY3, L-218 KY1 (policy), L-219 KY4, L-205, L-180 DS1/FG1, L-213 RA1, L-214 RA2, L-211/212 LV1/LV2, F-1, AI1/AI2, NT1, RX1, ED3/ED5, CAL, PO1/PO6, CH1, CO2, BO1, UL1, VE1, RT4, F2, ST1, FG2 | as 12-16 | (carried) | as before | CONFIRMED; all 23 earlier `repro_lead/` scripts exit 0 today | HELD / carried |
| L-163 CS-27 look-back, DB1/CS-28, L-166, L-170, L-181 SS2, L-203/204 FZ2/FZ3, MB1 residual, and the rest | as 12-16 | | | unchanged (master unchanged) | carried |

FIXED on master since the last report: none.

**Adjudication**
- **DC1 is LOW-MEDIUM, not Medium.** It is real and easy to fix. But the officer who downloads a document can already see the case file, and every write is audited. This is a gap in read-access logging. It matters for identity documents and privacy complaints, but it does not break any control. The fix is about five lines, so it should land early whatever its rating.
- **DC2 is LOW-MEDIUM.** The skeptic is right: deleting documents would be wrong, and the missing piece is a "superseded" marker.
- **DC4 is CONFIRMED, not PLAUSIBLE.** I proved it at runtime. Whether it is a defect is a policy choice, because an STR-related document may legitimately be added after exit.
- **FG4 is not new.** It is the same defect as L-210 (12-14), which the skeptic also notes. I keep L-210 at MEDIUM and count no new finding.
- **mlro-user over-rated again**, as on 12-16: both findings rated Medium come out as LOW-MEDIUM after adjudication.

## 4. Combined assessment
1. Tier 1 is unchanged: FZ1 and the CS-27 look-back. Master has been frozen for 24 days. `scripts/proposals/` now holds 23 lead proposal files, all unlanded.
2. The freshness cluster is next: DS1, ST1, SC1, RS1 (now including "no list loaded"), L-205, L-210/FG4 and SS2.
3. Disposition integrity (F-1 and KY2/KY3) and the operator lifecycle (RA1, RA2, LV1, LV2) are cheap bundles.
4. DC1 is the cheapest fix in the backlog: one audit call and one test.
5. Evidence is good: the lead re-ran both runtime claims today and they match the skeptic's source reading. Nothing new on tenant isolation or auth (DC7 holds).

## 5. Corrections I made
Branch `routine/2026-12-17-lead`, built on `routine/2026-12-16-lead`. I only added new files and did not change the `amlkit/` tree. No `/system/*` calls, no production calls, no secrets, synthetic data only. The scratch venv was built from `requirements.txt` and `requirements-dev.txt`. OCR was not relevant, so I did not install passporteye.
- Owed from 12-16: none.
- New `repro_lead/dc1_dc4_document_download_unaudited_2026_12_17.py` drives the real mobile routes with an officer bearer session. Output:
  ```
  upload: 200 {'document_id': 1, 'filename': 'passport.pdf', ...}
  download: 200 bytes_match: True audit rows before/after: 7 7
  document.* audit actions: ['document.upload']
  customer status: closed | upload after close: 200
  DC1_reproduced=True DC4_reproduced=True
  exit=0
  ```
- New HELD `scripts/proposals/2026-12-17-lead-document-access-audit.md` contains:
  - a DC1 diff (audit `document.download` after a successful read) and the test to add;
  - DC2, DC3, DC4 and DC5 options for Nadhir.
- Re-runs on `f3c8227`, saved in `reports/daily/2026-12-17/evidence/lead_on_f3c8227.txt`:
  - red-team's `probe_rescreen_stale.py`: identical output (true_positive alert 1 → 0 after reload; `datasets_used='[]'`);
  - `exit0_count=24 of 24` `repro_lead/` scripts.
- Commit SHA: in the final reply.

## 6. Decisions needed from Nadhir
1. **FZ1 (urgent, carried):** approve option 1 or option 2. Run the read-only production check for escalated UN/EOCN alerts.
2. **CS-27 look-back (carried):** confirm that a refresh and `rescreen_all` ran after 2026-11-18 14:36 UTC.
3. **Freshness cluster (carried):** DS1 + L-205 + L-210 + SC1 + RS1.
4. **Documents (new):**
   - approve the DC1 audit diff;
   - DC2: do you want a "superseded" marker?
   - DC4: upload after close: accept and flag, or refuse unless the user is an MLRO?
   - Should the web case file have document upload and download at all? Today only the mobile API has them.
5. **Disposition integrity and KYT policy (carried):** F-1 + KY2/KY3; KY1 (MLRO-only close of `high` alerts); KY4 (escalate to STR).
6. **Operator lifecycle (carried):** RA1 option A together with LV1/LV2.

## 7. Next run: carried over
- **Owed by the lead:** none.
  - If master moves, rebuild the venv and re-run all 24 `repro_lead/` scripts with `PYTHONPATH=.` and `PATH=/usr/local/bin:/usr/bin:/bin`.
- **Untested:**
  - SC1 on periodic-review output;
  - the web KYT alert page;
  - KYT → STR end to end;
  - reactivating an MLRO (MFA state);
  - a delisted entity with a linked freeze, at runtime: the 12-14 lead repro covers the SET NULL, but not the freeze page's display;
  - production alert loss from delisting;
  - partial parses of real EOCN/UN pages;
  - Gemini output;
  - escalated UN/EOCN alerts in production;
  - documents stored in GCS (local storage only).
- **Landing order:**
  1. FZ1 and CS-27;
  2. freshness cluster;
  3. disposition integrity;
  4. DC1 (trivial, can ride with any of the others);
  5. Option B floor;
  6. AI audit row and switch;
  7. RX1;
  8. ED3 with F-2;
  9. operator lifecycle.

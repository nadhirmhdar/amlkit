# Lead consolidated report: 2026-12-16

## 1. Headline: RED (carried). FZ1 is still the open HIGH item. New today: a closed transaction-monitoring (KYT) alert can be re-closed with the opposite decision by the same officer (KY2, confirmed at runtime), and SC1 also affects the web `/screen` page (confirmed at runtime).
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975` (`git ls-remote`, 2026-12-16). It has not changed in 23 days, and the newest PR is still #468. All six role branches were there on the first fetch. This is not a no-change run, because mlro-user and red-team raised new findings.

## 2. Per role
| Role | Job | One-line result | Evidence quality | My confidence |
|---|---|---|---|---|
| code-reviewer | done (no-change shortcut) | GREEN; CR set carried | `ls-remote`, PR refs | High |
| qa-regression | done (no-change shortcut) | GREEN; the 11-24 run (3023 passed, 2 skipped, 0 failed) still applies | `ls-remote`, `git log`, `gh api` | High |
| red-team | done (probe `probe_web_screen_stale.py`) | SC1 also on the web: the page says "no match / clear" when no list is loaded | runtime; **I re-ran it and got the same 4 rows** | High |
| compliance-specialist | done (no-change shortcut) | AMBER unchanged; the CS-27 look-back is still unconfirmed | `ls-remote`, `gh api` | High |
| mlro-user | done (driver `txn16`, mobile KYT) | KY1–KY5: four rated Medium, KY3 Low; KY6 refuted | JSON step log | High on the facts, but the severities are inflated (see 3) |
| skeptic | done (source read, no run) | KY2 Med-Low; KY1 is a policy choice; KY5 refuted; SC1 web L-M | file:line | High; my runtime check matches |

## 3. Consolidated findings
| id | Sev (lead) | Raised by | Skeptic | Lead verdict | Action |
|---|---|---|---|---|---|
| L-202 FZ1: an escalated sanctions alert creates no freeze obligation | **HIGH** | (carried) | Med-High | CONFIRMED; re-run today, exit 0 | HELD `2026-12-11-lead-fz1-escalated-freeze.md`; **Nadhir** |
| **L-216 KY2 (new)**: a closed KYT alert can be re-dispositioned (true positive → false positive) by anyone, including the officer who closed it. The row keeps only the last decision | **LOW-MEDIUM** | mlro-user (Med) | CONFIRMED Med-Low | **CONFIRMED at runtime** (new lead repro, exit 0). Cause: `manager.py:1173-1178` UPDATE has no status guard | HELD `scripts/proposals/2026-12-16-lead-kyt-disposition-guard.md`; land with F-1 |
| L-217 KY3 (new): a true-positive close needs no note; the false-positive note is only a 10-character length check | LOW | mlro-user, skeptic | CONFIRMED Low | CONFIRMED (same repro: TP with empty note → 200; `manager.py:1160`) | Same proposal |
| L-218 KY1 (new): there is no four-eyes review on high-severity KYT alerts | policy (L-M) | mlro-user (Med) | refuted as a bug | It is a stated design choice (`kyt.py:9-15`), not a defect | **Nadhir**: should a `high` KYT alert be closable by an MLRO only? |
| L-219 KY4 (new): there is no escalate or "file STR" action, and no link from a KYT alert to a report | LOW-MEDIUM | mlro-user (Med) | PLAUSIBLE | PLAUSIBLE: the API accepts only TP/FP (driver log: `escalated` → 400); the report-creation UI was not traced | **Nadhir** (product); red-team's `kyt-hardening.md` K6 is the same family |
| KY5: structuring "fired once" | none | mlro-user | refuted | REFUTED. The log shows the 40,000 AED IR posting was in the window (40,000 + 9,500 + 9,400 ≥ threshold) and the 9,300 posting was folded into the open alert (`kyt.py:209-213`). The remaining point (the alert does not say why it fired) is LOW | Closed; the explanation line rides with KY4 |
| KY6 | none | mlro-user | refuted | REFUTED | Closed |
| L-215 SC1, now including the web `/screen` page | **LOW-MEDIUM** (kept) | red-team (M-L), skeptic (L-M) | CONFIRMED L-M | **CONFIRMED at runtime on the web** (re-ran the probe as an MLRO: no datasets → "no match, clear", no warning words). The "untested" item from 12-15 is now closed | HELD in `2026-12-12-freshness-gate.md` (SC1 section) |
| L-210, L-205, L-180 DS1/FG1, L-213 RA1, L-214 RA2, L-211/212 LV1/LV2, F-1, AI1/AI2, NT1, RX1, ED3/ED5, CAL, PO1/PO6, CH1, CO2, BO1, UL1, VE1, RT4, F2, RS1, ST1 | as 12-15 | (carried) | as before | CONFIRMED; all 22 earlier `repro_lead/` scripts exit 0 today | HELD / carried |
| L-163 CS-27 look-back, DB1/CS-28, L-166, L-170, L-181 SS2, L-203/204 FZ2/FZ3, MB1 residual, and the rest | as 12-15 | | | unchanged (master unchanged) | carried |

FIXED on master since the last report: none (`git log f3c8227..origin/master` is empty).

**Adjudication**
- **KY2 is LOW-MEDIUM, not Medium.** The defect is real, and I reproduced it in one officer session. But every decision is audited with actor, status and note, and a KYT alert is a prompt to look closer, not a designation. It shares a cause with F-1 (a disposition UPDATE with no "only from open" guard), so the two fixes should land in one pass, as the skeptic noted.
- **KY1 is not a bug.** The skeptic is right that the code states the scope choice. Whether a high `large_cash` or `structuring` alert may be closed by an officer alone is a compliance decision, so I list it for Nadhir instead of rating it as a defect.
- **KY5 is refuted.** I checked the skeptic's arithmetic against mlro-user's log, which the skeptic had not read: transaction 3 (40,000 AED) was in the window and kept the total under the per-posting threshold. The rule worked.
- **mlro-user over-rated again.** Four findings were rated Medium; after adjudication none is above LOW-MEDIUM.
- **Duplicates:**
  - KY2 belongs with F-1;
  - KY4 and K6 are product gaps in the KYT area;
  - SC1 on the web is SC1, part of the freshness cluster.

## 4. Combined assessment
1. Tier 1 is unchanged: FZ1 and the CS-27 look-back. Master has been frozen for 23 days; 18 lead proposals are HELD.
2. Freshness cluster (DS1, ST1, SC1 on web and mobile, L-205, L-210, SS2/RS1) is the second priority. SC1 is now confirmed on both surfaces.
3. Disposition integrity: KY2/KY3 plus F-1 are one guard pattern ("close only from open", note required) across both alert tables. It is a cheap bundle.
4. Operator lifecycle (RA1, RA2, LV1, LV2) is unchanged and still a cheap bundle.
5. Evidence quality is good: two runtime checks re-run or written by the lead today, and both match the skeptic's source reading. Nothing new on tenant isolation or auth.

## 5. Corrections I made
Branch `routine/2026-12-16-lead`, built on `routine/2026-12-15-lead`. I only added new files and did not change the `amlkit/` tree. No `/system/*` calls, no production calls, no secrets, synthetic data only. The scratch venv was built from `requirements.txt` and `requirements-dev.txt`; OCR was not relevant.
- Owed from 12-15: none. The 12-15 "untested: SC1 on web `/screen`" item is now closed (red-team probe, re-run by me).
- New `repro_lead/ky2_kyt_alert_redisposition_2026_12_16.py` (real mobile route, officer bearer session). Output:
  ```
  triggered: ['large_cash'] alert_id 1
  officer TP, empty note: 200 {"ok":true}
  same officer flips closed TP -> FP: 200 {"ok":true}
  alert row now: ('false_positive', 'Seen receipt, fine.', 'Omar Officer')
  audit rows: 2
  KY2_reproduced=True
  exit=0
  ```
- New HELD `scripts/proposals/2026-12-16-lead-kyt-disposition-guard.md`. It contains:
  - a `status='open'` guard with a rowcount check;
  - a required note on every close;
  - a separate MLRO-only reopen;
  - the tests to add.
- Re-runs on `f3c8227`, saved in `reports/daily/2026-12-16/evidence/lead_on_f3c8227.txt`:
  - all 23 `repro_lead/*.py` exit 0;
  - red-team web SC1 probe: "no match, clear" for no datasets and for the stale-and-emptied list, and no warning words in any of the 4 states.
- Commit SHA: in the final reply.

## 6. Decisions needed from Nadhir
1. **FZ1 (urgent, carried):** approve option 1 or option 2. Run the read-only production check for escalated UN/EOCN alerts.
2. **CS-27 look-back (carried):** confirm that a refresh and `rescreen_all` ran after 2026-11-18 14:36 UTC.
3. **Freshness cluster (carried):** DS1 + L-205 + L-210 + SC1. Show coverage and staleness on web `/screen` and in the mobile JSON, to MLROs and not only to super-admins.
4. **Disposition integrity (new):** approve the KY2/KY3 guard together with F-1. Should reopening a closed KYT alert exist at all, and if so, MLRO-only?
5. **KYT policy (new):**
   - KY1: should `high`-severity KYT alerts be closable by an MLRO only, or by a reviewer?
   - KY4: do you want an "escalate to STR" action that links a KYT alert to a draft report?
6. **Operator lifecycle (carried):** RA1 option A together with the LV1/LV2 pick-list.
7. AI narrative and the rest as on 12-15.

## 7. Next run: carried over
- **Owed by the lead:** none.
  - If master moves, rebuild the venv and re-run all 23 `repro_lead/` scripts with `PYTHONPATH=.` and `PATH=/usr/local/bin:/usr/bin:/bin`.
- **Untested:**
  - SC1 on customer rescreen and periodic-review output;
  - the web KYT alert page (mlro-user got 404 at `/transactions`);
  - the KYT → STR path end to end (KY4);
  - reactivating an MLRO (MFA state);
  - production alert loss from delisting;
  - partial parses of real EOCN/UN pages;
  - Gemini output;
  - escalated UN/EOCN alerts in production.
- **Landing order:**
  1. FZ1 and CS-27;
  2. freshness cluster;
  3. disposition integrity (F-1 + KY2/KY3);
  4. Option B floor;
  5. AI audit row and switch;
  6. RX1;
  7. ED3 with F-2;
  8. operator lifecycle.

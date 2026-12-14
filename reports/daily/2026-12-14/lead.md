# Lead consolidated report: 2026-12-14

## 1. Headline: RED (carried). FZ1 is still the open HIGH item. New today and confirmed at runtime: any refresh that drops an entity also **deletes the alert records against it**, including closed ones and their four-eyes review rows (L-210, MEDIUM).
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975` (`git ls-remote`, 2026-12-14).
- Unchanged for 21 days. The newest PR is still #468; draft #411 (docs only) was touched again with no code change.
- All six role branches were present on the first fetch.
- This is not a no-change run, because red-team, skeptic and mlro-user raised findings.

## 2. Per role
| Role | Job | One-line result | Evidence quality | My confidence |
|---|---|---|---|---|
| code-reviewer | done (no-change shortcut) | GREEN; CR set carried | `ls-remote`, PR refs | High |
| qa-regression | done (no-change shortcut) | GREEN; the 11-24 full run (3023/2/0) still applies | `ls-remote`, `git log`, `gh api` | High |
| red-team | done (probe `probe_shrunken_refresh.py`) | FG3: a shrunken refresh is accepted (1000 → 3) | runtime output; **I re-ran it, exit 0, same numbers** | High. It duplicates L-205 |
| compliance-specialist | done (no-change shortcut) | AMBER unchanged; CS-27 still unconfirmed | `ls-remote`, `gh api` | High |
| mlro-user | done (driver `leaver14`) | LV1 Medium, LV2 Low, LV3 refuted | driver JSON log, step table | High. Severity over-rated (see 3) |
| skeptic | done (source read) | FG3 raised to Medium because of the alert cascade; LV1 rated Low-Medium | file:line, no run | High. **I confirmed the cascade at runtime** |

## 3. Consolidated findings
| id | Sev (lead) | Raised by | Skeptic | Lead verdict | Action |
|---|---|---|---|---|---|
| L-202 FZ1: an escalated sanctions alert creates no freeze obligation, on web and mobile | **HIGH** | mlro-user (carried), skeptic | Med-High | **CONFIRMED**; re-run today, exit 0 | HELD `2026-12-11-lead-fz1-escalated-freeze.md`; **Nadhir** |
| **L-210 (new)**: a refresh that drops an entity (ordinary delisting or a partial parse) cascade-deletes its `alerts` and `alert_reviews` rows. `freeze_obligations` and `reports` lose their `alert_id` | **MEDIUM** | skeptic (from red-team's FG3) | CONFIRMED Medium (by reading) | **CONFIRMED at runtime**: alerts 1→0, alert_reviews 2→0, freeze/report `alert_id` 1→NULL (`loader.py:158-168`, `db.py:366,428,740,759`). It answers the skeptic's open question about which child tables are affected | HELD `scripts/proposals/2026-12-14-lead-delist-keeps-alert-records.md`; **Nadhir** + compliance view on record-keeping |
| FG3 (red-team): shrunken refresh accepted | MEDIUM-LOW → merged into L-205 | red-team, skeptic | Medium | CONFIRMED (red-team probe re-run, exit 0). **Duplicate of L-205** (12-12) | HELD `2026-12-12-lead-fg2-load-shrink-guard.md`. Red-team also appended it to its own `2026-12-12-freshness-gate.md` |
| **L-211 LV1 (new)**: a leaver's alerts stay assigned to them; there is no inactive marker and no "work still owned" view | **LOW-MEDIUM** | mlro-user (Med), skeptic | CONFIRMED L-M | CONFIRMED by source: `review.py:497-516` writes free text with no check on the operator; `alerts.html:85-96` shows no marker. The runtime evidence is mlro-user's | **Nadhir** (UI change; can ride with the F9 pick-list) |
| L-212 LV2: assignment is free text, so an alert can be assigned to a deactivated or non-existent operator | LOW | mlro-user, skeptic | CONFIRMED Low | CONFIRMED; same as F9 (10-15) | merge with F9 |
| LV3: session revocation, review of a leaver's staged proposals, last-MLRO guard | none | mlro-user | refuted | REFUTED as a defect | Closed |
| L-206/207 AI2/AI1 | LOW-MEDIUM | (carried) | L-M | CONFIRMED; re-run today, exit 0 | HELD `2026-12-13-lead-ai-narrative-audit-and-notes.md` |
| L-180 DS1 = FG1 | MEDIUM | (carried) | Medium | CONFIRMED; re-run today, exit 0 | HELD `2026-11-27-lead-freshness-gate-all-mandatory.md` |
| L-205 FG2 residual (partial parse accepted, no breach) | **MEDIUM** (raised from L-M) | red-team, skeptic | Medium | CONFIRMED; re-run today, exit 0 | HELD `2026-12-12-lead-fg2-load-shrink-guard.md` |
| L-208/209 AI3/AI4, L-186 UL1, L-197..201 CAL, L-189 VE1, L-188 NT1, L-166 DB1, L-170 GEN1, L-163 CS-27, L-181 RS1 (SS2), L-203/204 FZ2/FZ3, MB1 residual and the rest of the 12-12 set | as 12-13 | | | unchanged (master unchanged) | HELD / carried |

FIXED on master since the last report: none (`git log f3c8227..origin/master` is empty).

**Adjudication**
- **L-210 is MEDIUM, and I agree with the skeptic.**
  - It fires on ordinary delisting, not only on a bad parse, so it happens in normal operation.
  - The records lost include closed dispositions and both four-eyes review rows.
  - `audit_log` survives, but the case record does not.
  - Not HIGH, because: the audit trail keeps the decisions; freeze and report rows survive (unlinked); a truncated parse is unlikely given that the adapters raise on malformed payloads.
- **L-205 goes from LOW-MEDIUM to MEDIUM.** A partial parse now triggers L-210 for the whole omitted part of the list, so the harm is no longer temporary.
- **Fix both:**
  - the shrink guard stops a bad parse;
  - the soft delist stops ordinary delisting from deleting records.
- **LV1 is LOW-MEDIUM, not Medium.** I agree with the skeptic:
  - `assigned_to` is a routing label, not an access control;
  - any active operator can still disposition or reassign the alert.
- **Duplicates:**
  - FG3 is L-205;
  - LV2 is F9;
  - red-team edited its own proposal file instead of the lead's L-205 proposal, so the two proposals now overlap. Nadhir should treat them as one item.

## 4. Combined assessment
1. Tier 1 is unchanged: FZ1 and the CS-27 look-back. Master has not moved in 21 days and 16 lead proposals are HELD.
2. The new finding (L-210) is a record-keeping gap in the sanctions pipeline. Together with L-205 it makes the freshness and refresh cluster (DS1, L-205, L-210, SS2/RS1) the second priority.
3. LV1/LV2 are UI hygiene for the leaver case. Cheap to fix with the F9 pick-list.
4. Evidence quality is good: red-team and lead runtime repros, skeptic file:line. mlro-user again over-rated a finding.
5. Nothing new was found in auth, tenant isolation or access control.

## 5. Corrections I made
Branch `routine/2026-12-14-lead`, built on `routine/2026-12-13-lead`.
- The `amlkit/` tree is identical to master (`git diff --stat origin/master -- amlkit` is empty).
- I only added new files.
- No `/system/*` calls, no production calls, no secrets, synthetic data only.
- The scratch venv was built from `requirements.txt` and `requirements-dev.txt`. OCR was not relevant.

Work done:
- Owed from 12-13: none.
- New `repro_lead/fg3_refresh_cascades_alert_records_2026_12_14.py`. Output:
  ```
  before: alerts = 1 alert_reviews = 2 freeze.alert_id = 1 report.alert_id = 1
  after partial load (3 of 100): entities = 3, alerts = 0, alert_reviews = 0, freeze.alert_id = None, report.alert_id = None, dataset.refresh audit rows = 2
  FG3_alert_cascade_reproduced=True
  exit=0
  ```
- New HELD `scripts/proposals/2026-12-14-lead-delist-keeps-alert-records.md`. It covers:
  - a soft delist (`entities.delisted_at`; drop names, tokens and identifiers only for entities that have alerts);
  - relisting;
  - the display badge;
  - tests to add.
- Re-runs on `f3c8227`, saved in `reports/daily/2026-12-14/evidence/lead_on_f3c8227.txt`:
  - FG3 cascade: 0
  - FZ1: 0
  - DS1: 0
  - FG2: 0
  - AI1/AI2: 0
  - red-team `probe_shrunken_refresh.py`: 0
- Commit SHA: in the final reply.

## 6. Decisions needed from Nadhir
1. **FZ1 (urgent, carried):** approve option 1 or option 2. Run the read-only production check for escalated UN/EOCN alerts.
2. **CS-27 look-back (carried):** confirm that a refresh and `rescreen_all` ran after 2026-11-18 14:36 UTC.
3. **L-210 (new):** approve the soft delist. Get a compliance view on whether alert and review records fall under the 10-year record-keeping policy.
   - A read-only production check would show how many alerts have already been lost: `audit_log` rows with action `alert.*` whose `object_id` no longer exists in `alerts`.
4. **Freshness cluster:** DS1 plus L-205 (50% shrink threshold with an MLRO override). Treat red-team's `2026-12-12-freshness-gate.md` FG3 section and the lead's L-205 proposal as one item.
5. **AI narrative (carried):** is the `GEMINI_API_KEY` secret set? Approve the audit row and the switch, and choose an option for `include_notes`.
6. **LV1/LV2:** approve an active-operator pick-list (fixes F9/LV2), an inactive-assignee marker, and an "N alerts assigned" prompt when deactivating an operator.
7. The rest as on 12-13: Option B floor, ED3/ED4/ED5, calendar, VE1/UL1, CO2, BO1, PO1/PO6, PO2, CH1, RX1, staleness bundle, F-1/F-2, RT4.

## 7. Next run: carried over
- **Owed by the lead:** none.
  - If master moves, rebuild the venv and re-run all 21 `repro_lead/` scripts with `PYTHONPATH=.`.
  - `test_entrypoint` needs `PATH=/usr/local/bin:/usr/bin:/bin`.
- **Untested:**
  - whether production has already lost alert rows to delisting (needs the read-only query in 6.3);
  - whether real EOCN/UN pages can parse partially (needs captured fixtures);
  - reactivating a leaver;
  - Gemini key and model output;
  - escalated UN/EOCN alerts in production;
  - the 12-08 untested list.
- **Landing order:**
  1. FZ1 and CS-27;
  2. freshness and refresh cluster (L-205 + L-210 + DS1);
  3. Option B floor;
  4. AI audit row and switch;
  5. RX1;
  6. ED3 with F-2;
  7. LV1/LV2 with F9.

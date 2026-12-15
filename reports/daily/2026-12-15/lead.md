# Lead consolidated report: 2026-12-15

## 1. Headline: RED (carried). FZ1 is still the open HIGH item. Two new LOW-MEDIUM findings, both confirmed at runtime today: reactivating a leaver brings back their old password (RA1), and ad-hoc screening returns `clear: true` when no list is loaded (SC1).
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975` (`git ls-remote`, 2026-12-15). It has not changed in 22 days. The newest PR is still #468. All six role branches were there on the first fetch. This is not a no-change run, because red-team and mlro-user raised new findings.

## 2. Per role
| Role | Job | One-line result | Evidence quality | My confidence |
|---|---|---|---|---|
| code-reviewer | done (no-change shortcut) | GREEN; CR set carried | `ls-remote`, PR refs | High |
| qa-regression | done (no-change shortcut) | GREEN; the 11-24 full run (3023/2/0) still applies | `ls-remote`, `git log`, `gh api` | High |
| red-team | done (probe `probe_screen_stale_clear.py`) | SC1: `clear=True` with no list or an emptied list | runtime output; **I re-ran it and got the same 4 rows** | High |
| compliance-specialist | done (no-change shortcut) | AMBER unchanged; CS-27 look-back still unconfirmed | `ls-remote`, `gh api` | High |
| mlro-user | done (driver `react15`) | RA1 Medium, RA2 Low, RA3 refuted | driver JSON log, step table | High. RA1 over-rated (see 3) |
| skeptic | done (source read, no run) | RA1 and SC1 both Low-Medium; RA2 Low | file:line | High. Agrees with my runtime check |

## 3. Consolidated findings
| id | Sev (lead) | Raised by | Skeptic | Lead verdict | Action |
|---|---|---|---|---|---|
| L-202 FZ1: an escalated sanctions alert creates no freeze obligation (web and mobile) | **HIGH** | mlro-user, skeptic (carried) | Med-High | CONFIRMED; re-run today, exit 0 | HELD `2026-12-11-lead-fz1-escalated-freeze.md`; **Nadhir** |
| **L-213 RA1 (new)**: reactivation only sets `is_active=1`. The old password works again, there is no forced reset, and trusted devices are kept | **LOW-MEDIUM** | mlro-user (Med), skeptic (L-M) | CONFIRMED L-M | **CONFIRMED at runtime** with a new lead repro (exit 0). `admin.py:563-591`; `password_hash` unchanged; no must-change column | HELD `scripts/proposals/2026-12-15-lead-reactivation-forces-reset.md`; **Nadhir** |
| L-214 RA2 (new): the reactivate and deactivate audit rows have `detail=None`, and the MLRO gets no preview of the alerts that come back to the person | LOW | mlro-user, skeptic | CONFIRMED Low | CONFIRMED (same repro: `('operator.reactivate', None)`) | in the same proposal; ride with LV1 |
| RA3: old sessions stay dead, only an MLRO can reactivate, the billing limit applies | none | mlro-user | refuted | REFUTED as a defect. My repro: the pre-deactivation session is still dead | Closed |
| **L-215 SC1 (new)**: `POST /api/v1/screen` returns `clear=True` with no coverage or staleness field when no list is loaded or the list is emptied | **LOW-MEDIUM** | red-team (M-L), skeptic (L-M) | CONFIRMED L-M | **CONFIRMED at runtime** (red-team probe re-run). `mobile.py:574-578`. On the web `/screen` page the MLRO sees no staleness banner (`helpers.py:176-181` shows it to super-admin only), so the same gap is PLAUSIBLE there; not run | Same family as ST1 (11-26) and DS1. HELD in red-team's `2026-12-12-freshness-gate.md` (SC1 section). One item with the freshness cluster |
| L-210 delist cascade-deletes alert and review records | **MEDIUM** (kept) | skeptic, lead | L-M today (Medium on 12-14) | CONFIRMED; re-run today, exit 0 | HELD `2026-12-14-lead-delist-keeps-alert-records.md` |
| L-205 FG2/FG3, partial parse accepted | MEDIUM | red-team, skeptic | Medium | CONFIRMED; re-run, exit 0 | HELD `2026-12-12-lead-fg2-load-shrink-guard.md` |
| L-180 DS1 = FG1 | MEDIUM | (carried) | Medium | CONFIRMED; re-run, exit 0 | HELD `2026-11-27-lead-freshness-gate-all-mandatory.md` |
| L-211 LV1 / L-212 LV2 (= F9) | L-M / LOW | (carried) | L-M / Low | CONFIRMED (source) | **Nadhir**; ride with RA1/RA2 |
| L-206/207 AI1/AI2, NT1, RX1, ED3/ED5, CAL, PO1/PO6, CH1, CO2, BO1, UL1, VE1, RT4, F1, F2, RS1, ST1 | as 12-14 | (carried) | as before | CONFIRMED; all 22 `repro_lead/` scripts exit 0 today | HELD / carried |
| L-163 CS-27 look-back, DB1/CS-28, L-166, L-170, L-181 SS2, L-203/204 FZ2/FZ3, MB1 residual, and the rest | as 12-14 | | | unchanged (master unchanged) | carried |

FIXED on master since the last report: none (`git log f3c8227..origin/master` is empty).

**Adjudication**
- **RA1 is LOW-MEDIUM, not Medium.** The skeptic's reasons hold: the MLRO acts on purpose and can reset the password first; old sessions stay revoked; a reactivated MLRO still goes through MFA. It matters for officers, who have only a password. It is still worth fixing, because the fix is cheap: `password_hash` is nullable (`db.py:402`), so reactivation can clear it and send a set-password link.
- **SC1 is LOW-MEDIUM.** The red-team and the skeptic agree. Production always has lists loaded, so the "empty" case is a broken or new deploy. The stale-but-populated case is DS1/ST1 again. The skeptic's mitigation is correct: `_persist` stores `datasets` on the screening record, so the evidence trail shows what was used; the gap is in what the user sees.
- **L-210 stays MEDIUM.** Today the skeptic lists the "delisting cascade" as Low-Medium; on 12-14 they rated it Medium and gave no reason for the change. It still fires on ordinary delisting and deletes closed dispositions and four-eyes rows. I keep MEDIUM.
- **Duplicates:**
  - SC1 belongs to ST1/DS1 (freshness cluster);
  - RA2 belongs to LV1;
  - RA1 and LV1 have the same cause (deactivation is a flag with no state cleanup), as the skeptic said.

## 4. Combined assessment
1. Tier 1 is unchanged: FZ1 and the CS-27 look-back. Master has been frozen for 22 days; 17 lead proposals are HELD.
2. Freshness and refresh cluster (DS1, ST1, SC1, L-205, L-210, SS2/RS1) is the second priority; SC1 adds "show coverage on every screening result" to the same fix.
3. Operator lifecycle (RA1, RA2, LV1, LV2/F9) is a cheap bundle: one admin change plus a pick-list.
4. Evidence quality is good: two runtime repros re-run by the lead; the skeptic's reading matched both. mlro-user over-rated again (Medium → L-M).
5. Nothing new in tenant isolation; the auth finding (RA1) needs an MLRO action to trigger it.

## 5. Corrections I made
Branch `routine/2026-12-15-lead`, built on `routine/2026-12-14-lead`. The `amlkit/` tree is identical to master (`git diff --stat origin/master -- amlkit` is empty). I only added new files. No `/system/*` calls, no production calls, no secrets, synthetic data only. The scratch venv was built from `requirements.txt` and `requirements-dev.txt`; OCR was not relevant.
- Owed from 12-14: none.
- New `repro_lead/ra1_reactivation_restores_old_password_2026_12_15.py` (drives the real web routes as an MLRO). Output:
  ```
  deactivate HTTP 303, reactivate HTTP 303, is_active=1
  password_hash unchanged across deactivate/reactivate: True
  forced-reset columns on operators: []
  pre-deactivation session alive after reactivate: False
  old password logs in after reactivate: True
  audit rows: [('operator.deactivate', None), ('operator.reactivate', None)]
  RA1_reproduced=True
  exit=0
  ```
- New HELD `scripts/proposals/2026-12-15-lead-reactivation-forces-reset.md`. It covers:
  - option A (clear `password_hash`, revoke trusted devices, add the open-alert count to the audit detail; no schema change);
  - option B (a `must_change_password` column);
  - tests to add.
- Re-runs on `f3c8227`, saved in `reports/daily/2026-12-15/evidence/lead_on_f3c8227.txt`:
  - all 22 `repro_lead/*.py` exit 0;
  - red-team SC1 probe: `clear=True` for no datasets and for the emptied list; `clear=False hits=1` for the fresh and the stale list.
- Commit SHA: in the final reply.

## 6. Decisions needed from Nadhir
1. **FZ1 (urgent, carried):** approve option 1 or option 2. Run the read-only production check for escalated UN/EOCN alerts.
2. **CS-27 look-back (carried):** confirm that a refresh and `rescreen_all` ran after 2026-11-18 14:36 UTC.
3. **Freshness cluster:** DS1 + L-205 + L-210 (soft delist, plus a compliance view on keeping alert records) + SC1 (coverage and an `incomplete` flag on every screening result; show the staleness banner to MLROs on `/screen`). Treat red-team's `2026-12-12-freshness-gate.md` and the lead's proposals as one item.
4. **Operator lifecycle (new):** approve RA1 option A (reactivation clears the password and sends a set-password link) together with the LV1/LV2 pick-list and an inactive-assignee marker.
5. **AI narrative (carried):** is the `GEMINI_API_KEY` secret set? Approve the audit row and the switch, and pick an `include_notes` option.
6. The rest as on 12-14: Option B floor, ED3/ED4/ED5, calendar, VE1/UL1, CO2, BO1, PO1/PO6, PO2, CH1, RX1, staleness bundle, F-1/F-2, RT4.

## 7. Next run: carried over
- **Owed by the lead:** none.
  - If master moves, rebuild the venv and re-run all 22 `repro_lead/` scripts with `PYTHONPATH=.` and `PATH=/usr/local/bin:/usr/bin:/bin`.
- **Untested:**
  - SC1 on the web `/screen` page and on customer rescreen output;
  - reactivating an MLRO (MFA state);
  - whether the mobile app checks staleness before trusting `clear`;
  - production alert loss from delisting (read-only query from 12-14 §6.3);
  - partial parses of real EOCN/UN pages;
  - Gemini output;
  - escalated UN/EOCN alerts in production.
- **Landing order:**
  1. FZ1 and CS-27;
  2. freshness cluster (L-205 + L-210 + DS1 + SC1);
  3. Option B floor;
  4. AI audit row and switch;
  5. RX1;
  6. ED3 with F-2;
  7. operator lifecycle (RA1/RA2 + LV1/LV2/F9).

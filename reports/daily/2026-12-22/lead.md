# Lead consolidated report: 2026-12-22

## 1. Headline: RED (carried). FZ1 is still the open HIGH item.
New today: when a list refresh cascade-deletes customer alerts, nothing is recorded that a firm can see (FG5). I rate it MEDIUM and CONFIRMED it with a new lead repro. The CSV formula-injection check came back clean.
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975` (`git ls-remote`, 2026-12-22), unchanged for 29 days; the newest PR is still #468. All six role branches were there on the first fetch. This is not a no-change run, because red-team (FG5) and mlro-user (CSV1–CSV4) report new material.

## 2. Per role
| Role | Job | One-line result | Evidence quality | My confidence |
|---|---|---|---|---|
| code-reviewer | done (no-change shortcut) | GREEN; CR set carried | `ls-remote`, PR refs | High |
| qa-regression | done (no-change shortcut) | GREEN; the 11-24 baseline (3023 passed, 2 skipped) still applies | `ls-remote` | High |
| red-team | done (source read, no probe) | FG5: a cascade delete leaves no org-visible trace; the loader comment's justification does not cover FG3 or decided alerts | file and function cited; **the lead reproduced it at runtime (exit 0)** | High |
| compliance-specialist | done (no-change shortcut) | AMBER unchanged; the CS-27 look-back is still unconfirmed | `ls-remote`, `gh api` | High |
| mlro-user | done (driver `csv22`/`csv22b`) | CSV1 REFUTED (exports are escaped); CSV2/CSV3 Low; CSV4 plausible | step table, evidence logs; lead checked the helper on master | High. Its "still open" list rates RK1/RK2 High; I keep them at MEDIUM (12-21 adjudication) |
| skeptic | done (source read) | FG5 Medium; CSV1 confirmed clean; proposes one "proposed-diff stage" in `load()` for FG3/FG4/FG5/PG1 | file:line (approximate, `~158-195`) | High. Line numbers check out: `loader.py:158-186` |

## 3. Consolidated findings
| id | Sev (lead) | Raised by | Skeptic | Lead verdict | Action |
|---|---|---|---|---|---|
| L-202 FZ1: an escalated sanctions alert creates no freeze obligation | **HIGH** | (carried) | Med-High | CONFIRMED; repro exits 0 today | HELD `2026-12-11-lead-fz1-escalated-freeze.md`; **Nadhir** |
| **L-236 FG5 (new)**: a refresh that cascade-deletes alerts writes only `dataset.refresh` (`org_id` NULL, detail `{entities,names,licence}`); there is no removed count or ids, no org-scoped row and no notification | **MEDIUM** | red-team (Low-Med) | Medium | **CONFIRMED at runtime**: `repro_lead/fg5_cascade_delete_no_trace_2026_12_22.py` exits 0. An escalated alert is gone, and the one new audit row is `('dataset.refresh', None, '{"entities": 9, "names": 9, "licence": "test"}')`. Code at `ingest/loader.py:158-186` | HELD in red-team's `scripts/proposals/2026-12-12-freshness-gate.md` (FG5 section, on `routine/2026-12-22-red-team`); folds into the L-210 FG4 fix |
| L-237 loader comment (`loader.py:158-162`) justifies the cascade only for "actively disputed" delistings | INFO | red-team, skeptic | Confirmed | CONFIRMED by reading | Update it with the FG4 fix |
| L-238 CSV1: formula injection in CSV exports | none | mlro-user | Confirmed clean | REFUTED as a defect. `api/csv_utils._escape_csv_formula` is applied in `helpers.py:341-343` (web), `mobile.py:1535-1536` and `:1911-1914` | Closed |
| L-239 CSV2: legitimate `-`/`+` values get an apostrophe | LOW | mlro-user, skeptic | Low | CONFIRMED (mlro-user's bytes). Expected trade-off | No action; optional note in the export help text |
| CSV3: free-text assignee | LOW | mlro-user, skeptic | Low | Duplicate of LV2 | Merged into LV2 |
| CSV4: audit export JSON cell starts with `{` | LOW | mlro-user, skeptic | Plausible | PLAUSIBLE (not every row type tested) | Carried |
| L-233 RK1, L-234 RK2 | MEDIUM | (carried) | Medium | CONFIRMED; repro exits 0 | HELD `2026-12-21-lead-risk-downgrade-governance.md`; **Nadhir** |
| L-232 PG1 purge-guard bypass, L-210 FG4, L-205/FG3, DS1/FG1 | as on 12-21 | (carried) | as before | CONFIRMED | Freshness cluster, one fix (see 4) |
| L-235 RK3, L-231 TH7, L-230 TH4, L-227–229 TH1–3, L-224–226 SG1–4, L-220–223, L-215–219, L-180, L-211–214, F-1, AI1/2, NT1, RX1, ED3/5, CAL, PO1/6, CH1, CO2, BO1, UL1, VE1, RT4, F2, ST1, FG2, L-163 CS-27, DB1/CS-28, rest | as on 12-21 | (carried) | as before | CONFIRMED; all 28 earlier `repro_lead/` scripts exit 0 today | HELD / carried |

FIXED on master since the last report: none (master unchanged).

**Adjudication**
- **FG5 is MEDIUM, above red-team's Low-Medium.** I side with the skeptic. FG4 deletes the record; FG5 means nobody can tell it was deleted. An inspector who asks for the alert history on a customer gets nothing, and the shared audit row cannot even say how many entities were removed. It stays below FZ1 because it needs a refresh that drops an entity some firm has an alert on.
- **The skeptic's "one proposed-diff stage in `load()`" is endorsed.** It matches the 12-21 assessment that a single snapshot-and-keep fix covers FG3, FG4, FG5 and PG1. Red-team's proposal file already holds the FG5 part.
- **The mlro-user "still open" list rates RK1, RK2, TH1, TH4 and NT1 High.** Those are its standing ratings. The lead adjudications from earlier runs stand: RK1/RK2 MEDIUM; the rest as on 12-21.

## 4. Combined assessment
1. Tier 1 unchanged: FZ1 and the CS-27 look-back. Master has been frozen 29 days; 28 lead proposal files are unlanded.
2. The freshness cluster now has five proven consequences (FG3 shrink, FG4 cascade, delisting, PG1 purge guard, FG5 no trace). They share one cause: `load()` treats a shorter source list as authoritative and stays silent about it.
3. Exports are sound against formula injection on every path reached. That closes a common audit question.
4. The governance cluster (TH1, RK1, RK2, TH3/RA1) is unchanged. RK2 part 1 is still the cheapest standalone fix.
5. Evidence quality is good. Today's one new defect claim was reproduced at runtime by the lead.

## 5. Corrections I made
Branch `routine/2026-12-22-lead`, built on `routine/2026-12-21-lead`. New files only; `amlkit/` untouched (`git diff --quiet origin/master HEAD -- amlkit` is empty). No production, no `/system/*`, no secrets, synthetic data only. Scratch venv from `requirements.txt` + `requirements-dev.txt`. OCR is not relevant (passporteye not used by any repro).
- Owed from 12-21: none.
- New `repro_lead/fg5_cascade_delete_no_trace_2026_12_22.py`, exit 0:
  ```
  alert rows left: 0
  new audit row: ('dataset.refresh', None, '{"entities": 9, "names": 9, "licence": "test"}')
  org_scoped_new_rows=0 refresh_detail_keys=['entities', 'licence', 'names'] mentions_removed=False
  FG5_no_trace_reproduced=True
  exit=0
  ```
- No new lead proposal. FG5 is HELD in red-team's existing freshness-gate proposal, so writing a second copy would only duplicate it.
- Re-runs on `f3c8227` (`reports/daily/2026-12-22/evidence/lead_on_f3c8227.txt`): `exit0_count=29 of 29`.
- Not re-run: mlro-user's `csv22` driver. I checked the escape helper call sites on master instead.
- Commit SHA: in the final reply.

## 6. Decisions needed from Nadhir
1. **FZ1 (urgent, carried):** choose option 1 or 2; run a read-only production check for escalated UN/EOCN alerts.
2. **CS-27 look-back (carried):** confirm that a refresh + `rescreen_all` ran after 2026-11-18 14:36 UTC.
3. **Freshness cluster (carried, now including FG5):** approve the single "keep and mark delisted, audit per org, notify MLRO" design for `load()` (DS1 + L-205 + L-210/PG1 + FG5 + SC1 + RS1). Optional owner-only read-only check: have any production alerts disappeared after a refresh (compare alert-id gaps against `dataset.refresh` times)?
4. **Risk governance (carried):** (a) approve RK2 part 1; (b) policy for a downgrade from high (MLRO-only, second-MLRO approval, or reason-plus-audit accepted).
5. **Threshold cluster (carried):** TH1 ceiling; TH2 audit diff; L-231 min(org, 0.85); production threshold and refresh-cadence checks.
6. **Record integrity (carried):** DC1 diff; SG2 A/B; SG1 field choice; DC2/DC4.
7. **Disposition / KYT (carried):** F-1 + KY2/KY3; KY1; KY4.
8. **Operator lifecycle (carried):** RA1 option A + LV1/LV2 (+CSV3) + TH3.

## 7. Next run: carried over
- **Owed by the lead:** none. If master moves, rebuild the venv and re-run all 29 `repro_lead/` scripts (`PYTHONPATH=.`, `PATH=/usr/local/bin:/usr/bin:/bin`).
- **Untested:** whether a risk downgrade appears on any MLRO queue or in the web UI; RK3 in code; the real (non-dry) purge path; CSV4 across all audit row types; web threshold banner; SG5 notes tab; `documents` UPDATE paths; client IP behind a proxy; SC1 on periodic review; web KYT alert page; KYT→STR end to end; MLRO reactivation MFA; the freeze page after delisting; real EOCN/UN partial parses; Gemini output; escalated UN/EOCN alerts in production; GCS documents; production refresh cadence.
- **Landing order:** 1 FZ1 + CS-27; 2 freshness cluster (FG1/FG3/FG4/FG5/PG1 as one `load()` change); 3 RK2 part 1; 4 disposition integrity; 5 audit bundle (DC1 + SG2 A/B + TH2); 6 governance cluster (TH1 ceiling → L-231 → TH4 banner; RK1 part 2; NT1 band); 7 Option B floor; 8 AI audit row and switch; 9 RX1; 10 ED3 with F-2; 11 operator lifecycle (RA1 + TH3).

# Lead consolidated report: 2026-12-12

## 1. Headline: RED (carried). FZ1 is now confirmed on mobile too. Red-team's new FG1 is the HELD L-180 DS1. Its FG2 "wipe" claim is refuted, but a narrower partial-parse defect (L-205) is confirmed at runtime.
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975` (`git ls-remote`, 2026-12-12). It has been unchanged for nineteen days. The newest PR is still #468. All six role branches were present on the first fetch. This is not a no-change run, because there were new findings from red-team and mlro-user.

## 2. Per role
| Role | Job | One-line result | Evidence quality | My confidence |
|---|---|---|---|---|
| code-reviewer | done (no-change shortcut) | GREEN; CR set carried | `ls-remote`, PR refs | High |
| qa-regression | done (no-change shortcut) | GREEN; the 11-24 full run (3023/2/0) still applies | `ls-remote`, `git log`, `gh api` | High |
| red-team | done (probe) | FG1 (one fresh list passes the gate), FG2 (empty list not flagged; wipe by reading) | runtime probe + evidence file; **lead re-ran it: exit 0, same output** | High on FG1; FG2 wipe claim wrong |
| compliance-specialist | done (no-change shortcut) | AMBER unchanged; CS-27 still unconfirmed | `ls-remote`, `gh api` | High |
| mlro-user | done (driver `mobfz12`) | FZ1 reproduced on mobile; MB1 Medium; MB2 refuted | driver JSON log, HTTP status table | High on FZ1; MB1 as framed is wrong |
| skeptic | done (source read) | FG1 = DS1; FG2 wipe refuted (`loader.py:43-44`); MB1 refuted | file:line, no run | High (lead checked each cited line) |

## 3. Consolidated findings
| id | Sev (lead) | Raised by | Skeptic | Lead verdict | Action |
|---|---|---|---|---|---|
| **L-202 FZ1**: an escalated sanctions alert is final and creates no freeze obligation. **Now also on mobile** (`POST /api/v1/alerts/{id}/confirm agree=false` gives `escalated`, a re-disposition returns 400, and mobile has no freeze route) | **HIGH** (unchanged) | mlro-user, skeptic | CONFIRMED Med-High | **CONFIRMED**: lead repro re-run, exit 0 (`FZ1_reproduced=True`). Mobile result taken from mlro-user's driver log | HELD `2026-12-11-lead-fz1-escalated-freeze.md`; **Nadhir**. Fix should also make the mobile response say no freeze was started |
| L-180 DS1 = **FG1 (red-team, duplicate)**: `datasets_fresh()` passes when one of the UN and UAE local lists is stale (`loader.py:267-297`) | MEDIUM (unchanged; red-team said medium-low) | skeptic (11-27), red-team | CONFIRMED Medium | **CONFIRMED** again: red-team probe and `ds1_partial_stale_gate` both exit 0 | HELD `2026-11-27-lead-freshness-gate-all-mandatory.md`; **Nadhir** |
| **L-205 FG2 residual (new)**: a partial parse (1 of 100) is accepted. It deletes the other 99, stamps a fresh `last_refresh`, and `staleness_report` shows no breach | **LOW-MEDIUM** (new) | red-team (as "wipe"), skeptic (narrowed) | PLAUSIBLE L-M | **CONFIRMED at runtime** (`repro_lead/fg2_load_shrink_guard_2026_12_12.py`, exit 0) | HELD `scripts/proposals/2026-12-12-lead-fg2-load-shrink-guard.md`; **Nadhir** (threshold) |
| FG2 "zero parse wipes the list" | none | red-team | REFUTED | **REFUTED**: `loader.py:43-44` raises before any write; repro shows 100 entities kept | Closed |
| FG2a: a mandatory row with zero entities is not a breach in `staleness_report` | LOW | red-team, skeptic | CONFIRMED L-M | CONFIRMED (probe output: `EMPTY ... stale-breach list=[]`). Under DS1 it is masked by the other list | Folded into L-205 proposal |
| MB1: mobile `/review-queue` omits alerts awaiting second review | **none as framed**; residual LOW | mlro-user | REFUTED | **REFUTED as framed**: `/review-queue` is the periodic-CDD list by design (`mobile.py:1419-1427`). Residual: `GET /api/v1/alerts` defaults to `status="open"` (`mobile.py:1320`), so staged alerts appear only with `status=pending_review` or on `/dashboard` (`pending_review`, `alert_staged_total`) | Fold the residual into the FZ1/FZ2 notification work; no separate item |
| MB2: mobile four-eyes and MFA parity | none | mlro-user | refuted | REFUTED as a defect | Closed |
| L-203 FZ2, L-204 FZ3 | LOW-MEDIUM / LOW | mlro-user | as 12-11 | CONFIRMED 12-11 | Folded into FZ1 proposal |
| L-186 UL1, L-197..201 CAL, L-189 VE1, L-188 NT1, L-166 DB1, L-170 GEN1, L-163 CS-27, L-181 RS1 (SS2), and all other items carried on 12-11 | as 12-11 | | | unchanged (master unchanged) | HELD / carried |

FIXED on master since the last report: none (`git log f3c8227..origin/master` is empty).

**Adjudication.**
- **FZ1 stays HIGH.** The mobile result removes the skeptic's mitigation on the phone path: a mobile MLRO cannot recover through a freeze route at all. The risk re-rating to high/EDD that mlro-user observed is a flag, not a TFS freeze.
- **DS1/FG1 is MEDIUM**, siding with the skeptic over red-team's medium-low. It is the only fail-closed gate, and it does not cover `/screen` or rescreen (SS2/RS1).
- **FG2 is split.** Red-team's wipe claim is wrong: the zero guard exists. The skeptic's untested residual is real, and the lead showed it at runtime, so it is Low-Medium and not Plausible.
- **MB1 sides with the skeptic.** The endpoint is correctly scoped. The real gap is discoverability of staged alerts on mobile, which belongs with FZ2.
- **Duplicates:**
  - FG1 duplicates DS1 (11-27).
  - Red-team's `2026-12-12-freshness-gate.md` duplicates the lead's DS1 and L-205 proposals. Land them as one change with SS2/RS1.

## 4. Combined assessment
1. FZ1 is a TFS control failure on both clients and remains tier 1 with the CS-27 look-back.
2. The freshness-gate cluster (DS1, L-205, SS2, RS1) is one coherent fix to sanctions-list integrity, and should follow the Option B floor.
3. There has been no movement on master for 19 days. The HELD backlog is now 14 lead proposals, none applied.
4. Today's evidence is strong. The two over-claims (FG2 wipe, MB1) were caught by the skeptic and checked by the lead.

## 5. Corrections I made
Branch `routine/2026-12-12-lead`, built on `routine/2026-12-11-lead` (`1a1c359`). Its `amlkit/` tree is identical to master. Only new files were added. No `/system/*` calls, no production calls, synthetic data only. A scratch venv was built from `requirements.txt`; OCR was not relevant.
- Owed from 12-11: none.
- New `repro_lead/fg2_load_shrink_guard_2026_12_12.py`. Output:
  ```
  initial load: entities = 100
  (a) zero parse: refused (un_consolidated: no entities parsed; refusing to clear existing data); entities = 100
  (b) partial parse (1 of 100): accepted, entities = 1, refreshed_at = 2026-12-12T03:36:03+00:00
  (c) staleness_report breach for un_consolidated = False
  FG2_zero_guard_present=True FG2_partial_parse_wipe=True no_breach=True
  FG2_residual_reproduced=True
  exit=0
  ```
- New HELD `scripts/proposals/2026-12-12-lead-fg2-load-shrink-guard.md`: a shrink guard on mandatory lists (default 50%), and a zero-entity row counted as a breach.
- Re-ran on `f3c8227`, direct exits:
  - red-team `probe_freshness_gate.py`: exit 0;
  - `ds1_partial_stale_gate_2026_11_27.py`: exit 0;
  - `fz1_escalated_no_freeze_2026_12_11.py`: exit 0.
  
  All are saved in `reports/daily/2026-12-12/evidence/lead_on_f3c8227.txt`.
- Not re-run: the other 16 `repro_lead/` scripts, because master is the same SHA they passed on.
- Commit SHA: in the final reply.

## 6. Decisions needed from Nadhir
1. **FZ1 (urgent, carried):** approve option 1 (recommended) or option 2. Run the read-only production check for escalated UN/EOCN alerts. The fix must cover the mobile `/confirm` response.
2. **CS-27 look-back (carried):** confirm that a refresh and `rescreen_all` ran after 2026-11-18 14:36 UTC.
3. **Freshness cluster:** approve DS1 (require every mandatory list), and L-205 with a shrink threshold (50% proposed) plus a manual override for a genuine mass delisting.
4. **Option B floor (L-166, L-170, L-188); ED3/ED4/ED5; calendar; VE1/UL1:** as on 12-11.
5. CO2, BO1, PO1/PO6, PO2, CH1, RX1 bound, staleness bundle, F-1/F-2, RT4: as on 12-10.

## 7. Next run: carried over
- Owed by the lead: none. If master moves, rebuild the venv and re-run all 19 `repro_lead/` scripts with `PYTHONPATH=.`. `test_entrypoint` needs `PATH=/usr/local/bin:/usr/bin:/bin`.
- Untested:
  - per-adapter behaviour on real partial parses (needs captured fixtures);
  - how a mobile client renders the default `/alerts` list next to staged alerts;
  - whether production holds escalated UN/EOCN alerts;
  - mail-scanner prefetch of verify links;
  - the 12-08 untested list.
- Landing order:
  - tier 1: FZ1 and CS-27;
  - then the Option B floor;
  - then the freshness cluster (DS1 + L-205 + SS2/RS1);
  - then RX1, then ED3 with F-2.

# Lead consolidated report: 2026-12-29

## 1. Headline: RED (carried). FZ1 is still the open HIGH item. New today: UBO entry, UB1–UB6 from mlro-user, plus UB3', which the lead sharpened to MEDIUM. Adding a nominee after onboarding leaves the stored risk rating at `low` until some later reassessment.
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975` (`git ls-remote`, 2026-12-29). It has not changed for 36 days. No PR was opened or merged after #468. Draft #411 (docs only) was updated at 00:46 UTC and was not re-reviewed. All six role branches were there on the first fetch. This is not a no-change run, because mlro-user reports new findings.

## 2. Per role
| Role | Job | One-line result | Evidence quality | My confidence |
|---|---|---|---|---|
| code-reviewer | done (no-change shortcut) | GREEN; CR set carried | `ls-remote`, PR refs | High |
| qa-regression | done (no-change shortcut) | GREEN; 11-24 baseline (3023 passed, 2 skipped) holds | `ls-remote`, PR list | High |
| red-team | done (minimal, no probe) | AMBER; ten open items unchanged | `ls-remote` | High |
| compliance-specialist | done (no-change shortcut) | AMBER; CS-27 look-back still unconfirmed | `ls-remote`, `git log`, `gh api` | High |
| mlro-user | done (drivers `ubo29`, `ubo29b`) | AMBER-low; UB1–UB4 and UB6 confirmed, UB5 plausible, UB7 refuted | step table, `mlro-user-evidence/log_ubo29*.json` | High (lead reproduced UB1–UB4 and UB6) |
| skeptic | done (source read) | UB1 Med-Low, UB3 partly refuted (rating lag instead), UB6 Low-Med, UB2/UB4 Low; mobile parity added | file:line; not run | High. It did **not** take the DX1 challenge the 12-28 report asked for |

## 3. Consolidated findings
| id | Sev (lead) | Raised by | Skeptic | Lead verdict | Action |
|---|---|---|---|---|---|
| L-202 FZ1: escalated sanctions alert creates no freeze obligation | **HIGH** | (carried) | Med-High | CONFIRMED (12-24 repro; master unchanged) | HELD `2026-12-11-lead-fz1-escalated-freeze.md`; **Nadhir** |
| **L-261 UB3' (new)**: adding a UBO (web `routers/ubo.py:66-81`, mobile `mobile.py:1018-1033`) calls only `add_ubo` and `screen`. Neither triggers a re-rating. | **MEDIUM** | mlro-user (UB3, medium), skeptic (re-framed as rating lag) | Partly refuted → lag | **CONFIRMED (runtime)** | HELD `scripts/proposals/2026-12-29-lead-ub-ubo-entry.md`; **Nadhir** |
| **L-262 UB1 (new)**: no route to correct, remove or supersede a UBO row. A wrong percentage still counts against the 100% cap. | **MEDIUM-LOW** | mlro-user (med), skeptic (Med-Low) | Confirmed | CONFIRMED (repro: only POST routes) | HELD same proposal (needs a schema decision) |
| **L-263 UB6 (new)**: the web form and `UboAddRequest` cannot pass UBO nationality or DOB, so UBOs are screened on the name only | **LOW-MEDIUM** | mlro-user (low), skeptic (Low-Med, plus mobile) | Confirmed | CONFIRMED (repro) | HELD same proposal |
| **L-264 UB2 (new)**: `control_type` is free text (stored "wizard") | LOW | mlro-user, skeptic | Confirmed | CONFIRMED (runtime) | HELD same proposal |
| **L-265 UB4 (new)**: the same person can be added twice, with no warning | LOW | mlro-user, skeptic | Confirmed | CONFIRMED (runtime) | HELD same proposal |
| UB5: the alert does not say the hit is on a UBO | none | mlro-user (plausible) | Not verified | **REFUTED**. `alerts.html:168-170` renders the UBO's name and "beneficial owner of {customer}" (`queries.py:585-586`). `customer.html:255` and `evidence.html:137` also label it. Only the percentage is missing (cosmetic). | Closed |
| UB7: screening below 25%, Arabic spellings, tenant isolation, 100% cap | none | mlro-user | Refuted | REFUTED | Closed |
| L-255 DX1: ID document expiry is never monitored | MEDIUM | (carried, lead) | **not challenged** | CONFIRMED (12-28 static repro) | HELD `2026-12-28-lead-no-case-notes-dx1-doc-expiry.md`; **Nadhir** |
| L-256..L-260 NO4, NO1, NO3, NO2, NO6 (case notes) | LOW-MED / LOW | (carried) | | CONFIRMED | HELD same 12-28 proposal |
| L-252..L-254 SL3, SL1, SL2; L-251 AP3+AP4; L-248..L-250 FB1–FB3; L-244..L-247 LK1–LK4; L-240 IDLE1/MB6–MB8 | LOW to MED-LOW | (carried) | | CONFIRMED | HELD (12-23 to 12-27 proposals) |
| FG5, FG4, FG3, DS1/FG1, PG1, SC1/RS1 (freshness cluster) | MEDIUM | (carried) | Medium | CONFIRMED | HELD freshness-gate design |
| RK1, RK2 | MEDIUM | (carried) | Medium | CONFIRMED | HELD `2026-12-21-lead-risk-downgrade-governance.md` |
| DB1/CS-28, CS-27 look-back, all other carried items (12-22/12-26 lists) | as before | (carried) | as before | as before | HELD / carried |
| RT-COV: no test pins any open finding | LOW (process) | (carried) | | PLAUSIBLE | Fix PRs must add the repros as tests first |

FIXED on master since the last report: none (master unchanged).

**Adjudication**
- **UB3': MEDIUM.** The skeptic is right that the rule exists (`ownership_state()` scores `ubo_undisclosed` at 45 and `nominee_or_bearer` at 40, `ruleset.yaml:110-111`), so mlro-user's "never told" is partly wrong. But the rule only runs at reassessment time. I ran the risk-raising direction, which neither role ran. A legal customer was onboarded `low` (score 10) with a 100% owner. A `nominee` row was then added the way the web route adds one. `ownership_state` became `nominee_or_bearer` (+40), but `risk_assessments` stayed at one row, `low`/10. A low-rated customer's next periodic review can be a long way off, so the stored rating understates the risk, and EDD is not triggered, for that whole time. That is above the skeptic's Low-Medium. It stays below HIGH because no screening is skipped: the UBO is still screened.
- **UB1: MEDIUM-LOW.** I side with the skeptic. The risk figure de-duplicates owners, so the damage is a blocked correction and a messy record, not a wrong rating. It is the same family as NO2/DC2/KY2.
- **UB6: LOW-MEDIUM.** The skeptic was right to widen it to mobile. It is the same single-signal matching pattern as NT1.
- **UB5:** I read the template that neither role read, and it is refuted.
- mlro-user still rates RK1/RK2/TH1/TH4/NT1 High, and the skeptic rates DB1/CS-28 High. My ratings stand (only FZ1 is HIGH) because there is no new evidence.

## 4. Combined assessment
1. Tier 1 is unchanged: FZ1 and the CS-27 look-back. Master has not changed for 36 days, and 35 lead proposals are unlanded.
2. UBO entry screens correctly and keeps tenants apart. The gaps are the risk lifecycle (no re-rating, no correction path) and data capture (no nationality, DOB or type allow-list).
3. UB3' belongs to the "rating only moves at reassessment" family, alongside RK1/RK2. One "re-rate on any CDD-data change" hook would close several of these items.
4. The DX1 challenge did not happen, so DX1 stays at MEDIUM, raised by the lead alone.
5. Evidence quality is good. The lead reproduced every new claim at runtime or from source.

## 5. Corrections I made
Branch `routine/2026-12-29-lead`, built on `routine/2026-12-28-lead` (no application code touched). New files only. No production access, no `/system/*`, no secrets, synthetic data only. Scratch venv from `requirements.txt` + `requirements-dev.txt`, run with `PYTHONPATH=. PATH=/usr/local/bin:/usr/bin:/bin`.
- **Owed from 12-28:** nothing was owed by the lead. The DX1 challenge was owed by the skeptic and was not done; it is carried below.
- New `repro_lead/ub_ubo_entry_2026_12_29.py`, exit 0 on `f3c8227`:
  ```
  UB3' risk_assessments before=(1, 1) after=(1, 1) stored rating=('low', 10.0) ownership_state fully_transparent -> nominee_or_bearer
  UB2 control_type stored: wizard
  UB4 duplicate rows: 2
  UB1 ubo routes: [('post', '/customers/{customer_id}/ubo'), ('post', '/customers/{customer_id}/ubo')]
  UB6 web route/UboAddRequest pass nationality or birth_date: False
  UB5 alert queue labels UBO hit: True
  UB1=True UB2=True UB3'=True UB4=True UB6=True reproduced=True
  exit=0
  ```
- New `scripts/proposals/2026-12-29-lead-ub-ubo-entry.md`. It is HELD because it changes `routers/ubo.py`, `mobile.py` and `cases/manager.py`, and UB1 needs additive schema columns. It covers: `reassess_risk` after a UBO add (`reset_review_clock` stays False), a `control_type` allow-list matching the three values the form offers, nationality and DOB fields passed to `screen`, a duplicate warning, and a supersede route instead of delete.
- Not re-run: the 36 earlier `repro_lead/` scripts (master unchanged), the mlro-user drivers, OCR (not needed today).

## 6. Decisions needed from Nadhir
1. **FZ1 (urgent, carried):** choose option 1 or 2, and run a read-only production check for escalated UN/EOCN alerts.
2. **CS-27 look-back (carried):** confirm that a refresh and `rescreen_all` ran after 2026-11-18 14:36 UTC.
3. **UB3' (new):** approve re-rating on a UBO add. Consider one general hook that re-rates on any CDD-data change, which would also cover RK1/RK2-style lags.
4. **UB1 (new):** approve a supersede model (additive columns, no hard delete) for correcting UBO rows.
5. **DX1 (carried):** ID-document expiry monitoring.
6. **Freshness cluster, SMTP, NO, SL/AP/FB (carried):** as on 12-28.
7. **Routine cadence (carried, 5 days):** run weekly, plus on any master or PR change, while master is frozen.

## 7. Next run: carried over
- **Owed by the lead:** none new. If master moves, rebuild the venv and re-run all 37 `repro_lead/` scripts.
- **For the skeptic (second ask):** challenge DX1 and UB3' (check whether any scheduled job or the periodic-review path re-rates soon enough to make UB3' LOW).
- **Untested:** the UBO Graphviz diagram and multi-level structures through the UI; mobile UBO at runtime (read only); long notes in the browser and the PDF; SL4; /apply rate limits; real email delivery; plus the 12-23 list.
- **Landing order:** as on 12-28. Put UB3' and UB2 beside the RK1/RK2 governance change; land UB1 with DX1 after FZ1.

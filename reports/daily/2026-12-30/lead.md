# Lead consolidated report: 2026-12-30

## 1. Headline: RED (carried). FZ1 is still the only HIGH item. New today: four LOW mobile UBO validation gaps (UM1–UM4). The lead reproduced UM1, the NaN that returns a 500, at runtime; the skeptic could not.
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975` (`git ls-remote`, 2026-12-30). It has not changed for 37 days. The newest PR is still #468. Draft #411 (docs only) was updated at 00:47 UTC and was not re-reviewed. All six role branches were there on the first fetch. This is not a no-change run, because mlro-user reports new findings.

## 2. Per role
| Role | Job | One-line result | Evidence quality | My confidence |
|---|---|---|---|---|
| code-reviewer | done (no-change shortcut) | GREEN; CR set carried | `ls-remote`, PR refs | High |
| qa-regression | done (no-change shortcut) | GREEN; 11-24 baseline (3023 passed, 2 skipped) holds | `ls-remote`, PR list | High |
| red-team | done (minimal, no probe) | AMBER; ten open items unchanged | `ls-remote` | High |
| compliance-specialist | done (no-change shortcut) | AMBER; CS-27 look-back still unconfirmed | `ls-remote`, `git log`, `gh api` | High |
| mlro-user | done (driver `ubo30`, mobile UBO) | AMBER-low; UM1–UM4 confirmed, UM5 refuted | step table, `mlro-user-evidence/log_ubo30.json` | High (lead reproduced UM1, UM2, UM4) |
| skeptic | done (source read; no venv, so nothing run) | UM1 plausible, UM2–UM4 confirmed Low | file:line | Medium. This is the **second time** it did not take the DX1/UB3' challenge |

## 3. Consolidated findings
| id | Sev (lead) | Raised by | Skeptic | Lead verdict | Action |
|---|---|---|---|---|---|
| L-202 FZ1: escalated sanctions alert creates no freeze obligation | **HIGH** | (carried) | Med-High | CONFIRMED (12-24 repro; master unchanged) | HELD `2026-12-11-lead-fz1-escalated-freeze.md`; **Nadhir** |
| **L-266 UM1 (new)**: `"ownership_pct": NaN` on mobile `POST /customers/{id}/ubo` returns 500 | LOW | mlro-user | Plausible (not run) | **CONFIRMED (runtime + traceback)**. The cause is `ValueError: Out of range float values are not JSON compliant: nan`, raised in Starlette `JSONResponse.render`: the default 422 handler echoes the input back. `app.py:145` registers no `RequestValidationError` handler. | HELD `scripts/proposals/2026-12-30-lead-um-mobile-ubo-validation.md` |
| **L-267 UM2 (new)**: no length cap on the UBO name (10,000 characters → 200) | LOW | mlro-user | Confirmed | CONFIRMED (runtime) | HELD same proposal |
| UM3 = L-264 UB2: `control_type` is free text, on mobile too | LOW | mlro-user, skeptic | Confirmed | CONFIRMED (duplicate of UB2) | Merged into L-264 |
| **L-268 UM4 (new)**: UBO rows are accepted on a natural-person customer | LOW | mlro-user | Confirmed | CONFIRMED (runtime) | HELD same proposal; refuse or warn is a decision |
| UM5: totals, self-ownership, 200-row cap, all-or-nothing onboarding | none | mlro-user | Refuted | REFUTED | Closed |
| Probe (lead): NaN in a mobile transaction amount | none | lead | | Not a defect: 400 from the `math.isfinite` guard (`manager.py:1068`) | Closed |
| L-261 UB3': no re-rating after a UBO add | MEDIUM | (carried) | not re-challenged | CONFIRMED (12-29 runtime) | HELD `2026-12-29-lead-ub-ubo-entry.md`; **Nadhir** |
| L-262 UB1, L-263 UB6, L-264 UB2(+UM3), L-265 UB4 | MED-LOW / LOW-MED / LOW / LOW | (carried) | | CONFIRMED | HELD same 12-29 proposal |
| L-255 DX1: ID document expiry is never monitored | MEDIUM | (carried, lead) | **not challenged (2nd miss)** | CONFIRMED (12-28 static repro) | HELD `2026-12-28-lead-no-case-notes-dx1-doc-expiry.md`; **Nadhir** |
| L-256..L-260 NO4, NO1, NO3, NO2, NO6 | LOW-MED / LOW | (carried) | | CONFIRMED | HELD 12-28 proposal |
| L-240..L-254 (SL, AP, FB, LK, IDLE/MB) | LOW to MED-LOW | (carried) | | CONFIRMED | HELD (12-23 to 12-27 proposals) |
| FG5, FG4, FG3, DS1/FG1, PG1, SC1/RS1 (freshness cluster) | MEDIUM | (carried) | Medium | CONFIRMED | HELD freshness-gate design |
| RK1, RK2 | MEDIUM | (carried) | Medium | CONFIRMED | HELD `2026-12-21-lead-risk-downgrade-governance.md` |
| DB1/CS-28, CS-27 look-back, all other carried items (12-22/12-26 lists) | as before | (carried) | as before | as before | HELD / carried |
| RT-COV: no test pins any open finding | LOW (process) | (carried) | | PLAUSIBLE | Fix PRs must add the repros as tests first |

FIXED on master since the last report: none (master unchanged).

**Adjudication**
- **UM1: LOW, CONFIRMED.** mlro-user and the skeptic agree on Low, and I agree. It needs an authenticated session and writes nothing. I raised the verdict from the skeptic's PLAUSIBLE because I ran it: the 101% control gives 422, and NaN gives 500, with the traceback above. The wider claim that every validated field is affected is only partly true. Transactions return 400 through a domain guard, and `/admin/threshold` range-checks the value. Any `field_validator` that raises on non-finite input does hit the same handler, so the proposal fixes it once, app-wide, by not echoing `input`. That also stops the handler echoing passwords or long values back in 422 bodies.
- **UM4: LOW.** It does no harm to the risk score, and the rows are still screened. Whether to refuse them or only warn is a product decision.
- I endorse the skeptic's cross-cutting point: one shared "bounded text / known enum" helper would close NO1, UB2/UM3, UM2 and FB1–FB3 together.
- Disagreements carried, with no new evidence, so my ratings stand: mlro-user rates RK1/RK2/TH1/TH4/NT1 High, and the skeptic rates DB1/CS-28 High. Only FZ1 is HIGH.

## 4. Combined assessment
1. Tier 1 is unchanged: FZ1 and the CS-27 look-back. Master has not changed for 37 days, and 36 lead proposals are unlanded.
2. Mobile UBO entry enforces the structural rules: cap, self-ownership, row limit, atomic onboarding. The gaps are input hygiene only, all LOW.
3. UM1 shows one app-wide weakness: the default validation handler can 500 and echoes raw input.
4. The skeptic has missed the DX1/UB3' challenge twice, so both stay at the lead's own MEDIUM.
5. Evidence is good. The lead reproduced every new claim at runtime.

## 5. Corrections I made
Branch `routine/2026-12-30-lead`, built on `routine/2026-12-29-lead`. New files only; no application code touched. No production access, no `/system/*`, no secrets, synthetic data only. Scratch venv from `requirements.txt` + `requirements-dev.txt`, run with `PATH=/usr/local/bin:/usr/bin:/bin PYTHONPATH=.`.
- **Owed from 12-29:** nothing was owed by the lead. The skeptic owed the DX1/UB3' challenge and did not do it; it is carried below.
- New `repro_lead/um_mobile_ubo_validation_2026_12_30.py`, exit 0 on `f3c8227`. It runs the real app through TestClient, with a registered org and an MLRO with MFA settled:
  ```
  UM1 NaN ownership_pct -> 500 | control 101 -> 422
  UM2 10,000-char name -> 200
  UM4 UBO on natural-person customer -> 200
  probe NaN transaction amount -> 400 {"detail":"transaction amount must be a positive, finite number"}
  UM1=True UM2=True UM4=True reproduced=True
  exit=0
  ```
  Traceback, from the same script with `raise_server_exceptions=True`: `starlette/responses.py:200 render` → `json.dumps` → `ValueError: Out of range float values are not JSON compliant: nan`.
- New `scripts/proposals/2026-12-30-lead-um-mobile-ubo-validation.md`. It is HELD because it changes `app.py` wiring (a `RequestValidationError` handler that strips `input`/`ctx`) and `cases/manager.py` (a name-length cap and a `control_type` allow-list). It also includes the UM4 decision.
- Not re-run: the 37 earlier `repro_lead/` scripts (master unchanged), the mlro-user driver, OCR (not needed today).

## 6. Decisions needed from Nadhir
1. **FZ1 (urgent, carried):** choose option 1 or 2, and run a read-only production check for escalated UN/EOCN alerts.
2. **CS-27 look-back (carried):** confirm that a refresh and `rescreen_all` ran after 2026-11-18 14:36 UTC.
3. **UB3' / UB1 (carried):** re-rate on a UBO add, or a general hook that re-rates on any CDD-data change; and a supersede model for UBO corrections.
4. **UM4 (new, minor):** refuse UBOs on natural-person customers, or allow them with a warning?
5. **DX1, freshness cluster, SMTP, NO, SL/AP/FB (carried):** as on 12-28.
6. **Routine cadence (carried, 6 days):** run weekly, plus on any master or PR change, while master is frozen. Daily runs now mostly produce LOW input-hygiene findings.

## 7. Next run: carried over
- **Owed by the lead:** none new. If master moves, rebuild the venv and re-run all 38 `repro_lead/` scripts.
- **For the skeptic (third ask):** challenge DX1 and UB3' (does any scheduled job or the periodic-review path re-rate soon enough to make UB3' LOW?). Run UM1-style checks in a venv rather than skipping them.
- **Untested:** other `field_validator` models on mobile with the same NaN path (the onboarding UBO list, `mobile.py:589-595`); cross-firm mobile UBO add (it was blocked by the MFA lock); the UBO Graphviz diagram; long notes in the PDF; SL4; /apply rate limits; real email delivery; plus the 12-23 list.
- **Landing order:** as on 12-29. Put the UM handler and the bounded-text helper with the NO1/UB2 fixes, after FZ1.

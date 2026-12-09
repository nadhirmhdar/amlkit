# Lead consolidated report: 2026-12-09

## 1. Headline: AMBER. Master has been unchanged for sixteen days. Today's only new item is CO2 (LOW): the privacy notice does not say vendor super-admins can open a firm's data. BO1 is now confirmed at runtime by a second role.
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975` (`git ls-remote`, 2026-12-09), unchanged since 11-24. Newest PR is still #468. Only draft #411 (docs) was updated. All six role branches were present on the first fetch. This is not a no-change run, because mlro-user raised CO1/CO2.

## 2. Per role
| Role | Job | One-line result | Evidence quality | My confidence |
|---|---|---|---|---|
| code-reviewer | done (no-change shortcut) | GREEN; CR-52/53/54 and the rest carried | `ls-remote`, PR refs | High |
| qa-regression | done (no-change shortcut) | GREEN; the 11-24 full run (3023/2/0) still applies | `ls-remote`, `git log`, `gh api` | High |
| red-team | done (ran a probe) | BO1 reproduced through the signed webhook (HTTP path), with the existing test fixtures | evidence file `probe_billing_invoice_order_on_f3c8227.txt` | High (matches my 12-08 direct repro) |
| compliance-specialist | done (no-change shortcut) | AMBER unchanged; CS-27 still unconfirmed | `ls-remote`, `gh api` | High |
| mlro-user | done (driver `console09`) | CO1 refuted (console closed to non-super-admins; drill-downs audited); CO2 Low | driver log JSON | High (code read agrees) |
| skeptic | done (source read + red-team evidence) | BO1 Low, withdraws its 12-08 "self-corrects in seconds"; CO2 PLAUSIBLE Low | file:line, evidence file | High |

## 3. Consolidated findings
| id | Sev (lead) | Raised by | Skeptic | Lead verdict | Action |
|---|---|---|---|---|---|
| **L-196 CO2**: super-admin drill-downs (`api/routers/console.py:54-121`) show a firm's alerts and customers. They are audited into that firm's trail, but `web/templates/privacy.html` (whole file, 134 lines) never discloses vendor/support access. The `/console` overview (`console.py:34-51`) is not audited, but it shows per-org counts only | **LOW (new)** | mlro-user, skeptic | PLAUSIBLE Low | **CONFIRMED**: `co2_` exit 0, `privacy_mentions_vendor_access=False overview_audited=False` | HELD `scripts/proposals/2026-12-09-lead-co2-vendor-access-disclosure.md`; **Nadhir** (wording must match contract/DPA) |
| CO1 console access control + audit | none | mlro-user | refuted | **REFUTED** as a defect (read `console.py`: `require_super_admin` on all three routes; `audit(..., org_id=org_id)` on both drill-downs) | Closed |
| **L-195 BO1** invoice events unordered | LOW | red-team, skeptic | Low (corrected) | **CONFIRMED** twice: lead direct (12-08) + red-team signed webhook (12-09) | HELD (red-team `2026-12-08-billing-invoice-order.md`); see note |
| L-192 ED3 / L-193 ED4 / L-194 ED5 | MEDIUM / LOW / LOW | mlro-user, skeptic | agree | CONFIRMED 12-08 | HELD `2026-12-08-lead-ed3-ed5-customer-correction.md`; **Nadhir** |
| L-190 PO1 / L-191 PO6 | LOW-MEDIUM / LOW | mlro-user, skeptic | Low | CONFIRMED 12-08 | HELD 12-06; **Nadhir** |
| L-188 NT1 | MEDIUM-HIGH | mlro-user, skeptic | Med-High | CONFIRMED 12-08 | HELD 12-05; **Nadhir** |
| L-166 DB1/CS-28/CR-48, L-170 GEN1 | MEDIUM-HIGH / MEDIUM | 5 roles | High | CONFIRMED 11-24 | HELD; **Nadhir** |
| L-163 CS-27 look-back | HIGH (operational) | compliance, skeptic | carried | unconfirmed | **Nadhir** |
| L-189 VE1, L-183/185 RX1, L-176 F-1, L-177 F-2, L-180 DS1, L-181 RS1, L-178 ST-1, L-182 RT4, L-186 UL1, L-187 CH1, PO2-PO4, L-184 RX2/4/8 and the older carried set (as 12-08 table) | as 12-08 | | | unchanged (master unchanged; all 15 lead repros exit 0 on `f3c8227` per 12-08 evidence) | HELD / carried |

**Adjudication.**
- **CO2:** Low, and a governance gap, not a code defect. The control (audit into the viewed firm's trail) exists and works. What is missing is telling the firm that this access exists. The skeptic left it PLAUSIBLE because it searched only two templates. I read all of `privacy.html` and grepped every template, so I upgrade it to CONFIRMED. The unaudited overview is INFO: it shows only counts.
- **BO1:** the skeptic's correction is right. If the late `payment_failed` arrives last, nothing repairs the status until the next subscription event. Severity stays Low (billing is off by default; only creation is refused). My 12-08 note still applies: do not reuse the single `billing_last_event_created` marker for invoice events. Re-fetch the subscription or use a separate marker.
- **No contradictions** between roles today. The skeptic's RED is its carried DB1/CS-28 roll-up, so I keep AMBER.

## 4. Combined assessment
1. Sixteen days with no application change. Nothing regresses, and nothing gets fixed.
2. CO2 is a one-paragraph copy fix, but it must match the customer contract.
3. BO1 now has runtime proof on both paths. Land it before `AMLKIT_BILLING_ENABLED=1`.
4. Priorities are unchanged: CS-27 + Option B floor first, then RX1, then ED3 with F-2.

## 5. Corrections I made
Branch `routine/2026-12-09-lead`, built on `routine/2026-12-08-lead`. New files only. No `/system/*`, no production calls, no venv needed today (static check).
- Owed from 12-08: none.
- New `repro_lead/co2_console_privacy_disclosure_2026_12_09.py` (static read of the checked-out tree):
  ```
  drilldowns_audited=True
  overview_audited=False
  privacy_mentions_vendor_access=False
  CO2_reproduced=True
  exit=0
  ```
  Saved as `reports/daily/2026-12-09/evidence/lead_co2_on_f3c8227.txt`.
- New HELD `scripts/proposals/2026-12-09-lead-co2-vendor-access-disclosure.md` (privacy copy + optional overview audit + test).
- Not re-run today: the 15 earlier `repro_lead/` scripts. Master is the same SHA they all passed on in the 12-08 evidence, and the container lost the venv.
- Commit SHA: in the final reply.

## 6. Decisions needed from Nadhir
1. **CS-27 look-back (urgent, carried):** confirm that a refresh + `rescreen_all` ran after 2026-11-18 14:36 UTC.
2. **Option B exact-name floor (L-166 + L-170 + L-188):** approve `2026-12-05-lead-nt1-country-floor.md`.
3. **ED3/ED4/ED5:** approve the MLRO-only correction action (12-08 proposal).
4. **CO2 (new):** approve "Support access" wording on `/privacy`, checked against the contract/DPA.
5. **BO1:** before billing goes live, choose re-fetch-the-subscription (recommended) or a separate invoice marker.
6. PO1/PO6, PO2, VE1, CH1 entries, RX1 bound, UL1, staleness bundle, F-1/F-2, RT4: as 12-06.

## 7. Next run: carried over
- Owed by the lead: none. If master moves, rebuild the venv (`requirements.txt` + `requirements-dev.txt`; OCR skipped without passporteye) and re-run all 16 `repro_lead/` scripts with `PYTHONPATH=.`.
- Untested: how super-admin is granted in production (`/system/super-admin`, off limits); contract/DPA wording; ED3 via the UAE PASS backfill; everything on the 12-08 untested list.
- Landing order: as 12-08, with CO2 added to tier (8).

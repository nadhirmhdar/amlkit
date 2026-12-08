# Lead consolidated report: 2026-12-08

## 1. Headline: AMBER. Master unchanged for the fifteenth day. Two new findings, both confirmed by run today: L-192 ED3 (MEDIUM): a customer's identity details cannot be corrected after onboarding. L-193 BO1 (LOW): a Stripe invoice event delivered out of order leaves a paid organisation `past_due` (billing is off by default).
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975` (`git ls-remote`, 2026-12-08), unchanged since 11-24. Newest PR is still #468 (merged 11-23). The only PR updated since is draft #411 (docs only), at 2026-12-08 00:45 UTC (`gh api pulls?state=all&sort=updated`). All six role branches were present on the first fetch. This is not a no-change run: mlro-user raised ED3/ED4/ED5 and red-team raised BO1.

## 2. Per role
| Role | Job | One-line result | Evidence quality | My confidence |
|---|---|---|---|---|
| code-reviewer | done (no-change shortcut) | GREEN; CR-52/53/54 and the rest carried | `ls-remote`, PR refs | High |
| qa-regression | done (no-change shortcut) | GREEN; the 11-24 full run (3023/2/0) still applies | `ls-remote`, `git log`, `gh api` | High |
| red-team | done (source read, nothing executed) | BO1: invoice events skip the L-106 order guard; subscription ordering and checkout handling refuted | file reads; HELD proposal | High (I reproduced BO1) |
| compliance-specialist | done (no-change shortcut) | AMBER unchanged; CS-27 still unconfirmed; legal side PLAUSIBLE (no corpus) | `ls-remote`, `gh api` | High |
| mlro-user | done (driver `edit08`) | ED3 Medium, ED4/ED5 Low: no correction path, no "in error" exit reason, no duplicate warning | driver log + page HTML | High (I reproduced all three) |
| skeptic | done (source read) | ED3 confirmed Medium; BO1 confirmed Low, but red-team's "a year" impact overstated | file:line, no run | High |

## 3. Consolidated findings
| id | Sev (lead) | Raised by | Skeptic | Lead verdict | Action |
|---|---|---|---|---|---|
| **L-192 ED3**: no route or manager function corrects name, DOB, nationality or ID after onboarding. Identity writes are only the UAE PASS empty-field backfill (`cases/manager.py:1480-1511`) and mobile risk-factors (`api/mobile.py:935-955`, non-identity) | **MEDIUM (new)** | mlro-user, skeptic | Medium | **CONFIRMED**: `ed3_ed5_` walked 18 customer write routes (web + mobile) and found no edit route; exit 0 | HELD `scripts/proposals/2026-12-08-lead-ed3-ed5-customer-correction.md`; **Nadhir** |
| **L-193 ED4**: `EXIT_REASONS` (`manager.py:100-107`) has no "recorded in error / duplicate" reason | **LOW (new)** | mlro-user, skeptic | Low | **CONFIRMED** (same script) | same HELD proposal |
| **L-194 ED5**: same name + DOB under a new reference gives no duplicate warning (reference uniqueness is the only guard) | **LOW (new)** | mlro-user, skeptic | Low | **CONFIRMED**: 2 active records, both `OnboardingResult` | same HELD proposal |
| **L-195 BO1**: `invoice.payment_failed` sets `past_due` unconditionally; `invoice.paid` only revives `past_due`/`unpaid`; neither reads `billing_last_event_created` (`billing/service.py:176-198`, vs `:155-172`) | **LOW (new)** | red-team, skeptic | Low (impact overstated) | **CONFIRMED**: `paid`(t=2060) then `payment_failed`(t=2000) ends `past_due`; exit 0 | HELD on red-team branch `scripts/proposals/2026-12-08-billing-invoice-order.md`; lead note below |
| Same-second subscription events apply in arrival order | INFO | red-team, skeptic | agree | PLAUSIBLE (not run) | carried |
| Subscription out-of-order; `checkout.session.completed` | none | red-team | refuted | REFUTED (read `service.py:148-172`) | Closed |
| L-190 PO1 / L-191 PO6 | LOW-MEDIUM / LOW | mlro-user, skeptic | Low | CONFIRMED again (`po1_po6_` exit 0) | HELD 12-06; **Nadhir** |
| L-188 NT1 country penalty silences an exact name + DOB | MEDIUM-HIGH | mlro-user, skeptic | Med-High | CONFIRMED again (`nt1_` exit 0) | HELD 12-05; **Nadhir** |
| L-166 DB1/CS-28/CR-48, L-170 GEN1 | MEDIUM-HIGH / MEDIUM | 5 roles | High | CONFIRMED 11-24 | HELD; **Nadhir** |
| L-163 CS-27 look-back | HIGH (operational) | compliance, skeptic | carried | unconfirmed | **Nadhir** |
| L-189 VE1, L-183/185 RX1(+KYT), L-176 F-1, L-177 F-2, L-180 DS1, L-181 RS1, L-178 ST-1, L-182 RT4, L-186 UL1, L-187 CH1 | as 12-06 | | | CONFIRMED again today (all exit 0, evidence file) | HELD as before |
| PO2, PO3/PO4, L-184 RX2/RX4/RX8 and the older carried set (L-179, PC1/PC1b, L-174/175, L-172/171, L-168, L-167, CS-30, L-164, L-162, L-159, L-161, L-156, L-173, L-169, CR-52/53/54, CS-31, SL2, CR-50/51, HP2, RX6, AU2, AU3, NT2) | as 12-06 | | | unchanged (master unchanged) | HELD / carried |

**Adjudication.**
- **ED3:** I agree with Medium. Nothing is lost and every action is audited. But the screened name is the typed name, and the only workaround leaves a duplicate active record that is also screened and also on the review calendar. That is a screening-quality defect in the same family as NT1, though less severe, because the operator knows about the typo.
- **BO1:** Low. The skeptic is right that the usual `customer.subscription.updated` (order-guarded) normally corrects the status within seconds, so red-team's "a year away" is the worst case, not the expected one. Billing is off by default, and only creation is ever refused.
- **Lead note on BO1:** if the fix reuses the single `billing_last_event_created` marker for invoice events, then a newer invoice event would make an older, still-unapplied subscription event get skipped. Prefer red-team's alternative: on `payment_failed`, re-fetch the subscription and derive the status from it. Or keep a separate invoice marker.
- **Duplicates:** ED4 and ED5 are sub-items of the ED3 fix and are held in one proposal. The skeptic's RED headline is its carried roll-up of DB1/CS-28; nothing new justifies changing my AMBER.

## 4. Combined assessment
1. No application change for fifteen days. All 15 lead repros reproduce on `f3c8227`, including the two new ones.
2. ED3 is the only new item that matters for compliance. Its fix (MLRO-only correction with reason, old/new audit row and rescreen) needs a product decision.
3. BO1 is dormant while billing is off. Fix it before `AMLKIT_BILLING_ENABLED=1`.
4. Priorities are unchanged: CS-27 + Option B floor first, then RX1; ED3 joins the next tier with F-2, because both concern a customer whose screening does not match the record.

## 5. Corrections I made
Branch `routine/2026-12-08-lead`, built on `routine/2026-12-07-lead`. `git diff --stat origin/master HEAD -- amlkit tests` is empty. New files only, no `/system/*`, no production calls, no network beyond git and PyPI for the scratch venv (`requirements.txt` + `requirements-dev.txt`; without passporteye, OCR was not tested).
- Owed from 12-07: none.
- New `repro_lead/bo1_invoice_events_unordered_2026_12_08.py` (temp SQLite, calls `billing.service.handle_event` directly, no signature or network):
  ```
  invoice.paid (created=2060) -> processed; plan_status=active
  invoice.payment_failed (created=2000) -> processed; plan_status=past_due
  BO1_reproduced=True final_status=past_due
  exit=0
  ```
- New `repro_lead/ed3_ed5_no_identity_correction_2026_12_08.py` (walks the app's routes, checks `EXIT_REASONS`, and onboards twice using the repo's `tests/conftest.py:seed_fresh_dataset`): `ED3=True ED4=True ED5=True`, exit 0.
- New HELD `scripts/proposals/2026-12-08-lead-ed3-ed5-customer-correction.md` (outline diff + tests).
- Evidence `reports/daily/2026-12-08/evidence/lead_checks_2026_12_08_on_f3c8227.txt`: all 15 `repro_lead/` scripts exit 0.
- Commit SHA: in the final reply.

## 6. Decisions needed from Nadhir
1. **CS-27 look-back (urgent, carried):** confirm that a refresh + `rescreen_all` ran after 2026-11-18 14:36 UTC, and record the window.
2. **Exact-name floor, Option B (L-166 + L-170 + L-188):** approve `2026-12-05-lead-nt1-country-floor.md`.
3. **ED3/ED4/ED5 (new):** approve an MLRO-only "correct details" action (reason, old/new audit, rescreen, refused on stale lists). Should a "recorded in error" close still keep 10-year retention (my recommendation: yes)? Should the duplicate check be a warning only (recommended) or a block?
4. **BO1 (new):** before billing goes live, choose re-fetch-the-subscription (recommended) or a separate invoice-order marker.
5. PO1/PO6, PO2, VE1, CH1 entries, RX1 bound, UL1, staleness bundle, F-1/F-2, RT4: as 12-06.

## 7. Next run: carried over
- Owed by the lead: none. If master moves, rebuild the venv and re-run all 15 `repro_lead/` scripts with `PYTHONPATH=.`.
- Still untested: ED3 correction via the UAE PASS backfill (sandbox network); BO1 through the signed HTTP webhook; and everything on the 12-06 list (PO1 over HTTP, mobile policy endpoints, NT2, AU3, `purge_expired` dry run, `/admin/rescreen` over HTTP, F-1 with two real writers, `tests/test_entrypoint.py` on a clean run).
- Landing order: (1) CS-27 + Option B floor + DB2 + CH1 entries; (2) RX1 bound; (3) L-168 + CR-49; (4) delisting set with F-1; (5) L-169; (6) staleness bundle; (7) ED3/ED4/ED5 with F-2; (8) VE1 + UL1, PO1/PO6, BO1 (before billing on), EV1+EV4, CR-52, RT4, RX2/RX4/RX8 and the rest.

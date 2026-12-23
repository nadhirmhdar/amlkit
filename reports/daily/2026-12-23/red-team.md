# Red team daily, 2026-12-23 (short: master unchanged, no new probe)

## Instructions I ran under
Daily routine message (DATE 2026-12-23; shortcut applies when master is unchanged: probe one not-checked area, keep short; local only; push to `routine/2026-12-23-red-team`, never master; final reply = this report). Standing rules win: no production, no /system/*, no secrets, additive only, stop after delivery. GitHub state read with `git ls-remote` only.

## Headline: **AMBER (carried)**. Master has not moved since 2026-11-24; I found no further area I can check locally, so this run is a consolidation of what is open, with no new probe.

Master: `f3c8227121fbec1d4c3860c63b4a383a4656f975` (same as 2026-11-24 to 12-22). Newest PR still #468; none opened or merged since.

## What I did
Re-checked master and PR numbers, then listed every open finding from the 2026-11-20 to 12-22 reports with its evidence and held fix, so the owners can triage. The remaining unchecked items all need something I am not allowed or able to use here (production, live sources, a real proxy chain, real UAE PASS, Stripe live mode, `/system/*`).

## Open findings (all CONFIRMED unless marked; none fixed on master)
| ID | Area | Severity | First report | Evidence | Held fix |
|----|------|----------|--------------|----------|----------|
| PC1/PC1b | Two different same-name PEPs merge; the second never alerts, and dismissing the first keeps it hidden | low-medium | 2026-11-20/23 | `probe_pep_collapse*.py` | `scripts/proposals/2026-11-20-new-findings.md` |
| BO1 | Late `invoice.payment_failed` leaves a paid org `past_due` until the next subscription event (billing off by default) | low | 2026-12-08/09 | `probe_billing_invoice_order.py` | `2026-12-08-billing-invoice-order.md` |
| VE1 | `GET /verify-email` consumes the token and hands a session to whoever fetches it | low-medium | 2026-12-05/10 | `probe_verify_email_get.py` | `2026-12-05-verify-email-get.md` |
| FG1 | Onboarding gate passes with only one of the two mandatory lists fresh | medium-low | 2026-12-12 | `probe_freshness_gate.py` | `2026-12-12-freshness-gate.md` |
| FG3 | A shrunken refresh (1000 to 3 entities) is accepted; zero is refused | medium-low | 2026-12-14 | `probe_shrunken_refresh.py` | same file |
| FG4 | A removed entity deletes its alerts (including decided ones) and their four-eyes reviews; reports and freeze links are nulled; open-alert purge guard lost | medium | 2026-12-17 to 12-21 | `probe_rescreen_stale.py`, `probe_cascade_*.py`, `probe_purge_guard.py` | same file |
| FG5 | The refresh audit row is org-less and omits removed ids; no notice to the MLRO | low-medium | 2026-12-22 | source read | same file |
| SC1/RS1 | Web and mobile screening and rescreen say "clear" with no coverage warning when no list is loaded | medium-low | 2026-12-15 to 12-17 | `probe_screen_stale_clear.py`, `probe_web_screen_stale.py` | same file |
| TK1 | Unlock, verify-email and setup pages have no `noindex`; the unlock canonical URL contains the token | low | 2026-12-04/11 | `probe_noindex_token_pages.py` | idea in the reports |
| PW1 | No maximum password length (1 MB accepted) | low | 2026-11-24 | `probe_grant_trial.py` | idea in the reports |

Suggested order if someone picks these up: FG4 plus FG3 (one bad refresh can erase match records), FG1 and SC1 (screening says clean on thin coverage), then VE1, PC1, BO1, the rest.

## Not checked / BLOCKED
- Live EOCN/UN behaviour on truncated pages; the real purge path; a real proxy chain; real UAE PASS and Stripe live mode; the `/system/grant-trial` route over HTTP (standing rule).

## Files / commit
`reports/daily/2026-12-23/red-team.md` only. Branch `routine/2026-12-23-red-team` (built on the 2026-12-22 branch; no application code touched). Commit SHA: see final reply.

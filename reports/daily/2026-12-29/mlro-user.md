# mlro-user report, 2026-12-29

**Headline: AMBER (low).** master is unchanged. Adding a beneficial owner (UBO) on the web screens the name and enforces percentage limits, but the form accepts junk control types and missing percentages, and a UBO entry cannot be corrected or removed.

## Instructions I ran under
Routine "groAML daily: mlro-user". Local seeded instance only. No production, no /system/*, no secrets, additive-only. Report goes to branch `routine/2026-12-29-mlro-user`, never master. After delivery I stop: no polling, no CI re-checks, no reminders.

## Base
origin/master = `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged since 11-25. Highest PR ref still 468. Shortcut applied: one new workflow, adding UBOs to a legal-entity customer on the web (`ubo29`, `ubo29b`, logs in `mlro-user-evidence/`).

## What I did
Onboarded "Gulf Trading LLC" (legal customer, rated high) and added UBOs as the MLRO, an officer, another firm and an anonymous visitor.

| Step | Result |
|---|---|
| Clean UBO at 30% | added, screened clear, flagged as UBO |
| Sanctioned UN name at 10% (below the 25% UBO threshold) | added, "MATCH FOUND", alert opened; not flagged as UBO |
| Arabic-only spelling of a sanctioned name at 1% | "MATCH FOUND", second alert |
| Total pushing past 100% (30+10+70) | rejected, "cannot exceed 100%" |
| Negative or text percentage | rejected with a clear message |
| Control type "senior_official", no percentage | added and flagged as UBO |
| Control type "wizard" (invalid) | added silently, "screened clear" |
| Ownership entry with no percentage | added, "screened clear", not flagged |
| Same person entered twice | added twice, no warning |
| Officer adds a UBO | added at once, no review |
| Other firm adds to our customer | "Customer 1 not found." |
| Anonymous | redirected to login |
| Edit, delete or remove route for a UBO | 404 (none exist) |
| Audit | `ubo.add` per entry with name, percentage, flags |

## Findings
- **UB1, CONFIRMED, medium.** A UBO entry cannot be corrected, removed, marked verified or superseded on the web (no such routes). A typo in a name or percentage stays on the ownership picture, and the 100% cap then blocks the corrected entry. Only the stored `last_verified_at` set at creation exists, so there is no re-verification trail.
- **UB2, CONFIRMED, low.** The form accepts any control type ("wizard") and reports success; the entry just isn't flagged as a UBO.
- **UB3, CONFIRMED, medium.** An ownership entry without a percentage is accepted with only "screened clear". The MLRO is never told that no natural person has been identified at 25% or that the percentage is missing, which is what the ownership-opacity rating is meant to catch.
- **UB4, CONFIRMED, low.** The same name can be added twice with no warning; the percentages are summed against the 100% cap.
- **UB5, PLAUSIBLE, low.** The alert panel for a UBO hit names the customer ("Gulf Trading LLC") but does not say the match is on a beneficial owner and at what percentage; a reviewer must open the customer to learn it. I read the panel text only.
- **UB6, CONFIRMED, low (known pattern).** The web form takes no nationality or date of birth for a UBO, so UBO screening runs on the name alone and the review has no data to clear a false match.
- **UB7, REFUTED.** Screening of UBOs below 25%, Arabic spellings, tenant isolation and the 100% total all behave correctly.

## Still open, most important first
- High: RK1, RK2, TH1, TH4, FZ1, NT1.
- Medium: RA1, KY1, KY2, KY4, SG1, SG2, DC1, DC2, ED3, CAL1–CAL3, PO1, CH1, FZ2, MB1, AI1, AI2, LV1, TH2, TH3, LK1, LK2, SL1, SL3, NO4, UB1, UB3.
- The long standing list from earlier reports (not re-verified today).

## BLOCKED / not checked
- The UBO ownership diagram (Graphviz) output and multi-level (parent UBO) structures, which the web form cannot create.
- Mobile UBO paths.
- goAML XSD validation, adverse media (GDELT), tesseract OCR, SMTP, HSTS, payment sign-up, rate limiting. `/system/*` and production: not touched.

## Files
`reports/daily/2026-12-29/mlro-user.md`, `mlro_user_drive.py`, `mlro-user-evidence/`.

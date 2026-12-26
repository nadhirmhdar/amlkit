# Skeptic daily, 2026-12-26

## Instructions I ran under
Routine "groAML daily: skeptic" (fired 02:34 UTC). Refute the five roles' findings against origin/master; no production, no /system/*, no secrets, additive-only; push only to `routine/2026-12-26-skeptic`; stop after delivery.

## Headline: AMBER (carried RED items unchanged)
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged 33 days, newest PR #468. Only new input is mlro-user's `/apply` check (clean); reading the code behind its AP3/AP4 shows the thank-you page claims receipt whatever the mail outcome.

## Verdicts
- **AP1, AP2 → agree REFUTED.** `routers/public.py:~100-137`: CSRF, honeypot, `apps.validate`, consent stored, and the audit row (`application_submitted`) carries only id and delivery outcome, with a comment explaining why (auth_log outlives the 12-month applications purge).
- **AP3 (no mail configured → saved, nobody emailed) → CONFIRMED, Low-Medium; known.** `mail.send_application_notice` returns an outcome that is stored via `apps.record_delivery`, but the route then redirects to `/apply/thanks` for every outcome (`public.py:121,137`). So a failed or unconfigured send is invisible to the visitor and to the Grovisor team unless someone opens the applications viewer. Production configuration is unknown to me; CLAUDE.md says `AMLKIT_QUOTE_TO` needs `AMLKIT_SMTP_HOST` "or requests are only saved and printed to the log".
- **AP4 (no confirmation to the visitor; PLAUSIBLE) → CONFIRMED by reading the template, Low.** `apply_thanks.html` says "Thank you. The Grovisor team has your details and will contact you about a quotation using the email address you gave." It shows no reference number, sends no confirmation, and is the same page for a real submission, a honeypot hit, and a mail failure. For the not_configured/failed case the sentence is untrue in practice (the team may never have been told). Combined with AP3 this is the one point of substance: a prospect can be told we have their details while the only trace is a DB row. Cheap fix: an operator alert when outcome is not "sent" (log at error level or a daily count) and reword the page.
- **AP5 (5/hour, 30/day limits) → CONFIRMED present, not exercised.** `@limiter.limit("5/hour")` and `("30/day")` at `public.py:80-81`, applied to the form handler; per-IP, so a shared office NAT could exhaust it. Not tested (driver disables the limiter).
- **Red-team (no new probe; repeats the pause-the-routine suggestion) → NOTED.** Process only; ten open items unchanged.
- **Code-reviewer, QA, compliance:** no change.

## What the team missed
Nothing material beyond the AP3/AP4 pairing above. Note the honeypot, mail failure and success all return identical responses by design; the only observable difference is the DB row, so a monitoring check on `email_delivery != 'sent'` rows is the practical safeguard.

## Open (unchanged otherwise)
High: DB1/CS-28. Medium-High: FZ1, NT1. Medium: FG5, FG3, FG4/delisting cascade, RK1, RK2, TH1, TH2, TH4, CS-27 look-back, SS2, DS1/FG1, RS1, RX1, ED3 (+ED1/ED2), SO1, RL1, MA1/LM1, RP1, SS5, CR1, TD1, TX1, CL1, N3c, QU1, PC1b, CS-13, CS-14, 3.1, RT1. Medium-Low or Low-Medium: AP3, LK1, LK4, IDLE1, purge-guard bypass, TH3, SG1, DC1, DC2, KY2, KY4, KY1 (policy), SC1, RA1, RX2, CH1, VE1, CAL1-3, FZ2, FG2a, AI1, AI2, LV1. Low: AP4, AP5, FB1-FB3, LK3, MB7, MB8, CSV2-CSV4, RK3, SG2-SG5, DC3-DC6, KY3, RA2, PO1, PO6, BO1, ED4, ED5, CO2, CAL4, FZ3, AI3, AI4, LV2.

## BLOCKED / not checked
- No re-run of mlro-user's driver; verified by reading `routers/public.py` and `apply_thanks.html` on master.
- Production mail settings and the real delivery outcome; the super-admin applications viewer; the rate limits at runtime.
- Legal view of consent/retention wording (no corpus). Full suite not run (`test_entrypoint.py` fails under an `rm` shim).

## Files and commit
`reports/daily/2026-12-26/skeptic.md`, branch `routine/2026-12-26-skeptic`; SHA in the final reply.

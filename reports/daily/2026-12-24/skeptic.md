# Skeptic daily, 2026-12-24

## Instructions I ran under
Routine "groAML daily: skeptic" (fired 02:34 UTC). Refute the five roles' findings against origin/master; no production, no /system/*, no secrets, additive-only; push only to `routine/2026-12-24-skeptic`; stop after delivery.

## Headline: AMBER (carried RED items unchanged)
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged 31 days, newest PR #468. Red-team's only new point is a coverage observation (green tests, none covering the open findings). mlro-user's LK1/LK2 describe a documented per-account lockout trade-off; LK4 (no forgot-password) is the real gap.

## Verdicts
- **Red-team targeted suite and coverage gap → CONFIRMED as stated; Low (process).** 231 passed in the matching/PEP/billing/UAE PASS/grant-trial/Wikidata files; I did not re-run them. The point that none of the open findings (PC1, BO1, VE1, FG1/3/4/5, SC1/RS1) has a test, and `test_pep_dedupe.py` pins the PC1 merge, is a read-from-list claim; plausible and consistent with every repro they filed. It matters operationally: a fix needs new tests first, and their `repro_redteam/` probes are the starting point.
- **LK1 (anyone knowing an MLRO email can lock them out of the web) → CONFIRMED as behaviour, Low-Medium; mlro-user's "medium" is inflated.** `auth.login` (`auth.py:~508-606`): 8 consecutive failures (`MAX_FAILED_LOGINS`) set `locked_until` for 15 minutes; lock is per account, not per IP, and the file says so deliberately (`auth.py:73-77`: "per-account (not per-IP)..."). A lock sends the owner a single-use break-glass unlock email (30 min token, `auth.py:696-735`), audited (`operator.unlock_mailed`), and an MLRO can unlock. Mobile and MFA are separate locks. A sustained attacker can re-lock every 15 minutes (8 tries, well under the per-IP `10/minute` limit); the unlock link only helps while mail works. Why not Medium: the web login being down does not block screening that already runs on the mobile API or the scheduler, and the fix is a known trade-off (per-account plus per-IP counters, or a CAPTCHA after N failures).
- **LK2 (locked user sees "Incorrect email or password.") → REFUTED as a defect; deliberate.** The `login` docstring (`auth.py:~508-523`) says a distinct lock message would confirm the email exists and "say when to strike again", and that an operator who forgot which case applies "contacts their admin either way"; the lock cause is kept in `auth_log` (`reason: "locked"`). The unlock email is the intended notification. UX cost is real but it is the stated choice. (If mail is unconfigured, see LK3.)
- **LK3 (distinct message when mail is unconfigured) → CONFIRMED, Low; deliberate (UL1).** `AuthLockedMailUndeliverable` is raised only on the locking attempt, only for an account with a verified email, and its docstring says it is "deliberately specific" so a locked-out single-MLRO firm knows to ask for help (`auth.py:~93-99, 594-595`). It is therefore an account-existence oracle once per lock window exactly when SMTP is not configured. Whether production has SMTP is unknown; with mail configured the generic message is used.
- **LK4 (no self-service password reset) → CONFIRMED, Low-Medium.** The only password routes I find are change-password for a signed-in user (`routers/account.py:40-61`, `/profile/change-password`) and the MLRO-set reset (`admin.py:385-401`); no forgot-password or reset-token flow exists (grep of `amlkit/`). A forgotten password in a one-MLRO firm cannot be recovered in the product; the break-glass unlock only clears the lock (`consume_unlock_token`, `auth.py:750`), not the password. Recovery is outside the app (admin create-operator route). Same family as RA1/TH3: password reset is an MLRO action with no one-time link.
- **LK5 → agree REFUTED.**
- **Code-reviewer, QA, compliance:** no change.

## What the team missed
LK1, LK3 and LK4 form one picture: there is no recovery path for the one-MLRO tenant (lock, forgotten password, lost MFA), and the product's answer to each is "contact your other MLRO". Check whether single-operator mode (`AMLKIT_SINGLE_OPERATOR_MODE`) tenants have a documented recovery process; not checked.

## Open (unchanged otherwise)
High: DB1/CS-28. Medium-High: FZ1, NT1. Medium: FG5, FG3, FG4/delisting cascade, RK1, RK2, TH1, TH2, TH4, CS-27 look-back, SS2, DS1/FG1, RS1, RX1, ED3 (+ED1/ED2), SO1, RL1, MA1/LM1, RP1, SS5, CR1, TD1, TX1, CL1, N3c, QU1, PC1b, CS-13, CS-14, 3.1, RT1. Medium-Low or Low-Medium: LK1, LK4, IDLE1, purge-guard bypass, TH3, SG1, DC1, DC2, KY2, KY4, KY1 (policy), SC1, RA1, RX2, CH1, VE1, CAL1-3, FZ2, FG2a, AI1, AI2, LV1. Low: LK3, MB7, MB8, CSV2-CSV4, RK3, SG2-SG5, DC3-DC6, KY3, RA2, PO1, PO6, BO1, ED4, ED5, CO2, CAL4, FZ3, AI3, AI4, LV2.

## BLOCKED / not checked
- No re-run of the red-team suite or mlro-user's drivers; verified by reading `auth.py` and `routers/account.py` on master.
- Production SMTP configuration; real unlock-email delivery; single-operator-mode recovery; the per-IP `/login` limit behaviour under sustained attack.
- Legal view of access-availability duties (no corpus). Full suite not run (`test_entrypoint.py` fails under an `rm` shim).

## Files and commit
`reports/daily/2026-12-24/skeptic.md`, branch `routine/2026-12-24-skeptic`; SHA in the final reply.

# mlro-user report, 2026-12-24

**Headline: AMBER (low).** master is unchanged. Anyone who knows an MLRO's email can lock that MLRO out of the web for 15 minutes, and the MLRO is then told only "Incorrect email or password."

## Instructions I ran under
Routine "groAML daily: mlro-user". Local seeded instance only. No production, no /system/*, no secrets, additive-only. Report goes to branch `routine/2026-12-24-mlro-user`, never master. After delivery I stop: no polling, no CI re-checks, no reminders.

## Base
origin/master = `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged since 11-25. Highest PR ref still 468. Shortcut applied: one new workflow, web password lockout and unlock (`lock24`, `lock24b`, logs in `mlro-user-evidence/`). I did not find a self-service "forgot password" at all; the login page says "Contact your MLRO to reset it."

## What I did
As an anonymous visitor on the web login, I made ten wrong-password attempts against the MLRO's email, then signed in as that MLRO with the correct password. I repeated attempt eight against an unknown email to compare.

| Step | Result |
|---|---|
| Attempts 1 to 7, real MLRO email | "Incorrect email or password." |
| Attempt 8 | account locked; row shows `failed_login_count` 8 and `locked_until` 15 minutes ahead |
| Attempts 9 and 10 | back to "Incorrect email or password." |
| Real MLRO signs in with the correct password during the lock | "Incorrect email or password." (nothing says the account is locked) |
| Audit rows | `operator.unlock_mailed`; an unlock token was issued (1) |
| Same attempt 8 against an unknown email | "Incorrect email or password." |
| Attempt 8 on the real account in this local setup (no mail configured) | "account is locked and the unlock email could not be sent because email delivery is not configured. Contact your other MLRO to unlock the account." |

## Findings
- **LK1, CONFIRMED, medium (low if mail is configured).** An anonymous person can lock any account whose email they know, with eight wrong passwords from one place, so a sanctions screener can be taken offline during a deadline. Per-account lock, not per-IP, so the attacker is never blocked while the victim is. It lasts 15 minutes and repeats; an MLRO unlock (or the emailed link) clears it. For an MLRO, the effect also reaches the freeze and reporting clock.
- **LK2, CONFIRMED, medium.** The locked user sees the same "Incorrect email or password." as a typo, even with the right password. Only the emailed link, if it arrives, explains it. Nothing on the login page says "wait 15 minutes or ask your other MLRO". A person will keep retrying (and extending nothing, but losing time) and may reset a good password.
- **LK3, CONFIRMED locally, PLAUSIBLE in production (low).** When mail is not configured, attempt 8 against a real, verified account shows a different message ("account is locked... email delivery is not configured") while an unknown email never does. That lets a stranger test whether an email has an account. With mail configured the code raises the generic message instead, so this should not occur in production; I cannot confirm because I did not touch production.
- **LK4, CONFIRMED, low.** No self-service password reset exists. A forgotten password needs another MLRO; for a firm with one MLRO this means the only route is outside the product (the break-glass link only clears the lock, not the password, and the MFA lock only an MLRO can clear).
- **LK5, REFUTED.** Account lock on repeated failure works, is audited, and does not reveal account existence in the normal path (attempts 1 to 7 and after the lock).

## Still open, most important first
- High: RK1, RK2, TH1, TH4, FZ1, NT1.
- Medium: RA1, KY1, KY2, KY4, SG1, SG2, DC1, DC2, ED3, CAL1–CAL3, PO1, CH1, FZ2, MB1, AI1, AI2, LV1, TH2, TH3, LK1, LK2.
- The long standing list from earlier reports (not re-verified today).

## BLOCKED / not checked
- Real email delivery of the unlock link (no mail configured locally).
- Whether production has mail configured; I never open production.
- The IP rate limit on `/login` (driver disables the limiter; production adds a per-IP limit, which does not stop the per-account lock).
- goAML XSD validation, adverse media (GDELT), tesseract OCR, HSTS and payment sign-up. `/system/*` not touched.

## Files
`reports/daily/2026-12-24/mlro-user.md`, `mlro_user_drive.py`, `mlro-user-evidence/`.

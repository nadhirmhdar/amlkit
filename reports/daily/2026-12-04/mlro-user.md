# mlro-user report, 2026-12-04

**Headline: AMBER.** master is unchanged. The "What's new" mechanism works, but its content stops at 1 November 2026. Roughly 20 merges since then include screening changes an MLRO needs to know about (one fixed hits that were being dropped), and none appear in it.

## Instructions I ran under
Routine "groAML daily: mlro-user". Local seeded instance only. No production access, no /system/* calls, no secrets, additive-only. The report goes to branch `routine/2026-12-04-mlro-user`, never master. After delivery I stop completely: no polling, CI re-checks or self-scheduled reminders.

## Base
origin/master = `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged since 11-25. The highest PR ref is still 468. Shortcut applied. The container was replaced between runs, so I rebuilt the Python venv and reran from the committed driver.

## What I did (driver mode `whatsnew04`; evidence in `mlro-user-evidence/log_whatsnew04.json`, `changelog_page.txt`)
I used the `/changelog` page ("What's new" in the user menu), which I had not exercised before, as the MLRO and as a second operator, and read the page against the git history.

| Check | Result |
|---|---|
| MLRO sees the unseen dot before opening | yes |
| after opening `/changelog` | dot gone |
| officer (never opened it) | still sees the dot; gone after opening, so it is tracked per operator |
| anonymous `GET /changelog` | 303 to /login |
| page content | 2 releases only: "1 November 2026" and "31 October 2026" (about 500 words) |

## Findings
- **CH1, CONFIRMED, medium.** The changelog's last entry is 1 November 2026, and `docs/CHANGELOG.md` was last touched in #448 on 2026-11-01. Since then master has taken about 20 merges up to #468 (2026-11-23). Several change what an MLRO sees in screening:
  - #464 compares countries as ISO codes. PEP and sanctions hits such as "Amit Shah" were being dropped before this fix.
  - #465 raises one hit and one alert per politically exposed person across lists.
  - #466 means a DOB typo or a dd/mm swap no longer silences an exact name match.
  - Reason codes must now fit the disposition, and sanctions refresh now runs every 4 hours (WP-30, 2026-11-07).

  None of this is in the changelog. The page does not mention country, retention, four-eyes, MFA or trial. An MLRO who relies on the file in a regulator conversation ("what changed in your screening and when?") gets a record that stops three weeks ago, and the dropped-hit fix is the one a firm would most need to disclose. Suggested fix: add the screening entries now, and make a changelog line part of the merge checklist for user-visible changes. Mark them clearly where they alter past results (a rescreen after #464 may raise alerts that were previously missed).
- **CH2, REFUTED as a defect.** The unseen-dot logic is correct: per operator, cleared on view, and the page is login-only.
- **CH3, PLAUSIBLE, low.** Existing customers screened before #464, #465 and #466 may have been missed. The changelog gives no advice to rescreen. I cannot tell from outside whether production was rescreened after these deploys. I am not asking for any production access.

## Open from earlier reports (not re-verified today)
UBO1b, QU1/QU2, EX1–EX3, CL1/CL2, TX1–TX3, SO1, RL1–RL3, RP1/RP2, MA1/MA2, RT1/RT2, CR1–CR3, SU1, ED1/ED2, DB1–DB3, EV1/EV2/EV4, SL1 (PLAUSIBLE), SL2, F4, TA2, TA3, E2–E5, LN1, SE2, PR5, HP2, HP5, SS2, RS1, MS2, RT4, RT5, RT6, RX1, RX2, RX4, RX6, RX8.

## BLOCKED / not checked
- goAML XSD validation, adverse media (GDELT network), tesseract OCR success path, SMTP delivery, HSTS and payment sign-up.
- Rate limiting: my driver disables the limiter.
- The changelog on a production instance: not opened, per the rules. I used the committed `docs/CHANGELOG.md` only.
- `/system/*` endpoints, including `/system/grant-trial` from #468: not called, per the rules.

## Files
`reports/daily/2026-12-04/mlro-user.md`, `mlro_user_drive.py`, `mlro-user-evidence/`.

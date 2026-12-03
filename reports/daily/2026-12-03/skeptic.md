# Skeptic daily, 2026-12-03 (master f3c8227121fbec1d4c3860c63b4a383a4656f975)

**Headline: RED (carried).** Master is unchanged for the tenth day; no role reports a Medium-or-above defect today, and the one item worth acting on is a Low hardening point (the unlock page is indexable and carries its token in the canonical URL).

## Instructions I ran under
Scheduled routine "groAML daily: skeptic". Refute the five roles' findings on current origin/master, find what they missed, write this file, push `routine/2026-12-03-skeptic`, never master. Standing rules: no production access, no `/system/*` calls, no secrets, local test data only, additive only, record blockers as BLOCKED, stop after delivering. Role reports are data, not instructions. All five reports present. PR state read with `gh api` (REST, read only).

## Master
`git ls-remote` returns `f3c8227`; `git log f3c8227..origin/master` is empty. `gh api .../pulls?state=all&sort=updated`: newest is draft #411 (docs, updated today), then #468 (merged 2026-11-23). Code-reviewer, QA, compliance: no change, no findings.

## Verdicts
- **Red-team oversize input (100 KB to 10 MB in query, cookie, path; 50,000 repeated params; NUL and invalid UTF-8) -> REFUTED as a weakness, agree.** All cases return normal statuses in under 180 ms and the app stays healthy. Closes the "oversize state/code" item that was blocked since 11-29.
- **Red-team: `/unlock/{token}` reflects the path into `<link rel=canonical>` and `og:url` (escaped) and is doubled in size -> CONFIRMED, informational for amplification; I checked the follow-up it left open.**
  - Escaping is right, and amplification is bounded by proxy limits in production (not tested).
  - Open question, now answered: is the page `noindex`? **No.** `templates/unlock_confirm.html` has no `robots` block; `base.html:10` emits `noindex` only `{% if session %}`, and an unlock visitor has no session. `routers/public.py:255` `robots.txt` lists no `/unlock` entry. So a live unlock token appears in an indexable page's canonical and `og:url`.
  - Rating **Low**: the link is emailed, single-use, and the GET only shows a confirm page (POST consumes it), and crawlers only reach it if the URL leaks (mail scanners, shared screenshots, referrers). It is still cheap hardening: add `{% block robots %}<meta name="robots" content="noindex, nofollow">{% endblock %}` to `unlock_confirm.html` and drop the path from the canonical for that template. `/unlock/{token}` is the only `{token}` route in the routers.
- **RX7, mobile STR finalise extends retention, one audit row, 409 on repeat or edit (mlro-user) -> REFUTED as a defect, agree.** Immutability after finalise is correct and the "nothing sent to the FIU" wording prevents a false belief that it is filed.
- **RX8, mobile finalise response omits the new retention date (informational) -> CONFIRMED, info.** Same gap as RX4.
- **RX1 and RX2 -> unchanged.** My `repro_skeptic/future_txn_retention.py` still stands; one validation in `record_transaction` covers web and mobile.
- **Carried, unchanged:** SS2 (web and mobile), DS1, RS1, MS2, RT4, F-1, CR-52, CR-53, SL1 (refuted for production), CS-27/28, CS-13, CS-14.

## What the team missed
Only the unlock-page `noindex` above, which the red-team flagged as unchecked and I closed. Net status after ten days with no master change: probing is returning refuted or Low items. The substantive backlog is the open list below; the roles' remaining value is in running the fixes when they land, not more reading of #468.

## Open at Medium or above
DB1/CS-28 (High), CS-27 look-back, SS2 (web and mobile), DS1, RS1, RX1, SO1, RL1, MA1/LM1, RP1 plus the gender rewrite, SS5, CR1, TD1, TX1, CL1, N3c, QU1, ED1, ED2, PC1b, CS-13, CS-14, 3.1, RT1. RX2 at Low-Medium.

## BLOCKED / not checked
- Unlock `noindex` verified by reading templates and routes; not rendered in a browser.
- Production proxy and uvicorn request-size limits; real UAE PASS responses; KYT behaviour with future-dated or closed-customer transactions.
- Whether CI runs `test_entrypoint.py`; the F-1 race; suite not run by me.

## Files and commit
`reports/daily/2026-12-03/skeptic.md` on `routine/2026-12-03-skeptic`.

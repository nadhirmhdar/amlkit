# Lead consolidated report: 2026-12-25

## 1. Headline: RED (carried). FZ1 is still the open HIGH item. New today: three LOW findings about PII redaction (FB1–FB3), and the lead CONFIRMED them at runtime.
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975` (`git ls-remote`, 2026-12-25). It has not changed for 32 days, and the newest PR is still #468. All six role branches were there on the first fetch. This is not a no-change run, because mlro-user reports new findings.

## 2. Per role
| Role | Job | One-line result | Evidence quality | My confidence |
|---|---|---|---|---|
| code-reviewer | done (no-change shortcut) | GREEN; CR set carried | `ls-remote`, PR refs | High |
| qa-regression | done (no-change shortcut) | GREEN; 11-24 baseline (3023 passed, 2 skipped) still holds | `ls-remote`, PR list | High |
| red-team | done (minimal, no probe) | AMBER; the ten open findings are unchanged; suggests pausing the routine or running it weekly | `ls-remote` | High |
| compliance-specialist | done (no-change shortcut) | AMBER unchanged; CS-27 look-back still unconfirmed; #411 updated (docs only) | `ls-remote`, `git log`, `gh api` | High |
| mlro-user | done (driver `fb25`/`fb25b`) | GREEN (low); feedback widget holds against XSS, CSV formula injection, other firms and anonymous users; FB1–FB3 redaction gaps | step tables + `mlro-user-evidence/`; re-ran with a Luhn-valid Emirates ID before judging | High. The lead reproduced FB1/FB2 directly |
| skeptic | done (source read) | FB1–FB3 CONFIRMED Low; found the root cause of FB2 in the regex; adds that ordinary words get masked in the logs | file:line in `pii.py`, call sites; not run | High. The lead ran its claim and it holds |

## 3. Consolidated findings
| id | Sev (lead) | Raised by | Skeptic | Lead verdict | Action |
|---|---|---|---|---|---|
| L-202 FZ1: escalated sanctions alert creates no freeze obligation | **HIGH** | (carried) | Med-High | CONFIRMED (12-24 repro exit 0; master unchanged) | HELD `2026-12-11-lead-fz1-escalated-freeze.md`; **Nadhir** |
| **L-248 FB2 (new)**: the `_PASSPORT` regex (`pii.py:24-28`, IGNORECASE capture) masks the word after "passport", leaks the actual number, and masks ordinary words ("expired", "renewal") in every log line | **LOW** | mlro-user, skeptic (+ log angle) | Confirmed Low | **CONFIRMED** (runtime, see §5) | HELD `scripts/proposals/2026-12-25-lead-fb-pii-redaction.md` (diff tested on 8 cases) |
| **L-249 FB1 (new)**: the CSV export misses IBANs, phone numbers, and passport numbers that are quoted or separated from the label | **LOW** | mlro-user | Confirmed Low (outside documented scope) | **CONFIRMED** (runtime). I agree with the skeptic: phone/IBAN are outside the documented scope. The quoted passport is the FB2 regex defect | Same proposal: (b) wording now, (a) patterns later; **Nadhir** |
| **L-250 FB3 (new)**: no "do not enter customer data" warning on the widget | **LOW** | mlro-user | Confirmed Low | PLAUSIBLE (taken from the report; template not re-read) | Same proposal (b) |
| FB4: XSS / formula / tenant / role on feedback | none | mlro-user | Refuted | REFUTED as defect | Closed |
| L-244 LK1, L-247 LK4 | LOW-MEDIUM | (carried) | Low-Med | CONFIRMED (12-24 repro) | HELD `2026-12-24-lead-lk-lockout-recovery.md`; **Nadhir** |
| L-245 LK2, L-246 LK3(=UL1) | LOW | (carried) | | CONFIRMED | HELD / folded into UL1 |
| L-240 IDLE1 (+MB6), MB7, MB8 | LOW-MED / LOW | (carried) | | CONFIRMED | HELD `2026-12-23-lead-idle1-last-active.md` |
| FG5, FG4, FG3, DS1/FG1, PG1, SC1/RS1 | MEDIUM | (carried; red-team reaffirms) | Medium | CONFIRMED | HELD freshness-gate design |
| RK1, RK2 | MEDIUM | (carried) | Medium | CONFIRMED | HELD `2026-12-21-lead-risk-downgrade-governance.md` |
| DB1/CS-28, CS-27 look-back, and all other carried items (PC1/PC1b, BO1, VE1, TK1=UL1, PW1, TH1–TH7, SG1–SG5, DC1–DC6, KY1–KY4, F-1, AI1/2, NT1, RX1, ED3/5, CAL, PO1/6, CH1, CO2, RT4, F2, ST1, FG2, RA1, CSV2–CSV4, …) | as on 12-22 | (carried) | as before | as before | HELD / carried |
| RT-COV: none of the open findings is pinned by a test | LOW (process) | (carried) | | PLAUSIBLE | Fix PRs must add the repros as tests first |

FIXED on master since the last report: none (master unchanged).

**Adjudication**
- The ratings agree: everyone says Low. I keep FB2 at LOW and do not raise it. The export is MLRO-only and stays inside the firm, and Emirates IDs and emails are masked correctly. The false positives in the logs are the more practical problem, because a masked log line cannot be told apart from a real leak. Even so, nothing sensitive is exposed.
- Severity in mlro-user's "still open" list is above the lead's on several items (RK1/RK2/TH1/TH4 High, FZ1 High). The lead's earlier ratings stand. Only FZ1 is HIGH.
- Process (red-team, skeptic): both suggest a weekly cadence while master stays frozen. That is a decision for Nadhir. I note that 3 of the 6 roles used the no-change shortcut today.

## 4. Combined assessment
1. Tier 1 is unchanged: FZ1 and the CS-27 look-back. Master has been frozen for 32 days, and 31 lead proposal files are still unlanded.
2. The feedback widget is sound on security. Its redaction is weaker than it looks, because of one regex defect.
3. The freshness cluster is still the biggest structural risk after FZ1.
4. Every role now just repeats itself on an unchanged master. The routine costs more than it finds.
5. Evidence quality is good: the lead reproduced the new claims at runtime.

## 5. Corrections I made
Branch `routine/2026-12-25-lead`, built on `routine/2026-12-24-lead`. New files only. `amlkit/` is untouched. No production, no `/system/*`, no secrets, synthetic strings only. Owed from 12-24: none.
- New `repro_lead/fb2_passport_redaction_2026_12_25.py`, exit 0 on master `f3c8227` (`PYTHONPATH=. PATH=/usr/local/bin:/usr/bin:/bin`):
  ```
  missed_number: 'passport number is X1234567' -> 'passport [REDACTED-PASSPORT] is X1234567'
  false_positive_word: 'passport expired yesterday' -> 'passport [REDACTED-PASSPORT] yesterday'
  quoted: "passport 'X1234567'" -> "passport 'X1234567'"
  FB2_missed=True FB2_false_positive=True FB1_quoted_missed=True
  exit=0
  ```
  Also checked: `IBAN AE07033…` and `+971501234567` pass through unredacted.
- New `scripts/proposals/2026-12-25-lead-fb-pii-redaction.md`. HELD because it changes `amlkit/pii.py`. The proposed regex was checked on its own against 8 inputs: it masks the number in `passport number is …`, `passport '…'`, `Passport Number …`, `passport no: …` and `passport #…`, and leaves `passport expired` and `passport renewal` alone.
- Not re-run: the 31 earlier `repro_lead/` scripts (master unchanged since they all exited 0 on 12-24), the mlro-user driver, OCR (not involved).

## 6. Decisions needed from Nadhir
1. **FZ1 (urgent, carried):** choose option 1 or 2, and run a read-only production check for escalated UN/EOCN alerts.
2. **CS-27 look-back (carried):** confirm that a refresh and `rescreen_all` ran after 2026-11-18 14:36 UTC.
3. **Freshness cluster (carried):** approve the single `load()` design.
4. **Production SMTP and lockout/recovery (carried from 12-24):** LK2 change A; LK4: build reset (C), or document support as the recovery route.
5. **FB (new, small):** approve the `pii.py` regex fix. Choose (a) IBAN/phone patterns, or (b) wording on the widget and export only.
6. **Routine cadence (new):** red-team and skeptic both suggest weekly runs, plus runs on any change, while master stays frozen.
7. IDLE1, risk governance and the other clusters: carried as on 12-22/12-24.

## 7. Next run: carried over
- **Owed by the lead:** none. If master moves, rebuild the venv and re-run all 32 `repro_lead/` scripts.
- **Untested:** the feedback widget in a browser; whether feedback leaves the firm; `/login` rate limits under a sustained lock attack; delivery of the real unlock email; plus the 12-23 list.
- **Landing order:** as on 12-24, with the FB2 regex fix added as a small item next to IDLE1 and LK2 A.

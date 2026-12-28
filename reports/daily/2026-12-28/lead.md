# Lead consolidated report: 2026-12-28

## 1. Headline: RED (carried). FZ1 is still the open HIGH item. New today: case-notes NO1–NO4 (LOW to LOW-MEDIUM, CONFIRMED), plus one new MEDIUM from the lead's owed dead-code sweep: DX1, the app never monitors whether ID documents have expired.
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975` (`git ls-remote`, 2026-12-28), unchanged for 35 days. No PR opened or merged since #468. The only activity is draft #411 (docs), updated 2026-12-28 00:47 UTC, not re-reviewed. All six role branches were present on the first fetch. This is not a no-change run, because mlro-user reports new findings.

## 2. Per role
| Role | Job | One-line result | Evidence quality | My confidence |
|---|---|---|---|---|
| code-reviewer | done (no-change shortcut) | GREEN; CR set carried | `ls-remote`, PR refs | High |
| qa-regression | done (no-change shortcut) | GREEN; 11-24 baseline (3023 passed, 2 skipped) holds | `ls-remote`, PR list | High |
| red-team | done (minimal, no probe) | AMBER; ten open items unchanged | `ls-remote` | High |
| compliance-specialist | done (no-change shortcut) | AMBER; CS-27 look-back still unconfirmed | `ls-remote`, `git log`, `gh api` | High |
| mlro-user | done (drivers `note28`, `note28b`) | GREEN-low; NO1–NO4 confirmed, NO5 refuted | step table + `mlro-user-evidence/` | High (lead reproduced NO1, NO3, NO4) |
| skeptic | done (source read) | NO1–NO3 Low, NO4 Low-Medium, new NO6 (author is a name string) | file:line; not run | High |

## 3. Consolidated findings
| id | Sev (lead) | Raised by | Skeptic | Lead verdict | Action |
|---|---|---|---|---|---|
| L-202 FZ1: escalated sanctions alert creates no freeze obligation | **HIGH** | (carried) | Med-High | CONFIRMED (12-24 repro; master unchanged) | HELD `2026-12-11-lead-fz1-escalated-freeze.md`; **Nadhir** |
| **L-255 DX1 (new, lead)**: `documents.expiry_date` (`db.py:1165`) is written by no code path, and `check_document_expiry` (`cases/manager.py:2738`) is called only by tests. An ID that expires after onboarding is never flagged. | **MEDIUM** | lead (dead-code sweep) | n/a | **CONFIRMED** (static repro) | HELD `scripts/proposals/2026-12-28-lead-no-case-notes-dx1-doc-expiry.md`; **Nadhir** |
| **L-256 NO4 (new)**: no append-only trigger on `case_notes` (`db.py:486`); the audit row holds `note_id` only (`manager.py:1275-1276`), with no text or hash | **LOW-MEDIUM** | mlro-user (med), skeptic (Low-Med) | Confirmed | **CONFIRMED** (runtime) | HELD same proposal |
| **L-257 NO1 (new)**: no size cap on notes (200,000 chars stored) | **LOW** | mlro-user, skeptic | Confirmed | **CONFIRMED** (runtime) | HELD same proposal |
| **L-258 NO3 (new)**: notes accepted on a closed customer without a warning | **LOW** | mlro-user, skeptic | Confirmed | **CONFIRMED** (runtime) | HELD (UX text only) |
| **L-259 NO2 (new)**: no correction path and no "notes are permanent" hint | **LOW** | mlro-user, skeptic | Confirmed | CONFIRMED (no edit/delete route) | HELD (UX text only) |
| **L-260 NO6 (new)**: `case_notes.author` is free text; there is no operator id | **LOW** | skeptic | (own) | CONFIRMED (schema columns in repro) | HELD same proposal |
| NO5: XSS, cross-tenant writes, anonymous posts, posts without CSRF | none | mlro-user | Refuted | REFUTED | Closed |
| L-252..L-254 SL3, SL1, SL2 (alert-ageing KPIs) | MED-LOW / LOW / LOW | (carried 12-27) | | CONFIRMED | HELD `2026-12-27-lead-sl-alert-ageing-kpis.md` |
| L-251 AP3+AP4; L-248..L-250 FB1–FB3; L-244..L-247 LK1–LK4; L-240 IDLE1/MB6–MB8 | LOW to LOW-MED | (carried) | | CONFIRMED | HELD (12-23 to 12-26 proposals) |
| FG5, FG4, FG3, DS1/FG1, PG1, SC1/RS1 (freshness cluster) | MEDIUM | (carried) | Medium | CONFIRMED | HELD freshness-gate design |
| RK1, RK2 | MEDIUM | (carried) | Medium | CONFIRMED | HELD `2026-12-21-lead-risk-downgrade-governance.md` |
| DB1/CS-28, CS-27 look-back, all other carried items (12-22/12-26 lists) | as before | (carried) | as before | as before | HELD / carried |
| RT-COV: no test pins any open finding | LOW (process) | (carried) | | PLAUSIBLE | Fix PRs must add repros as tests first |

FIXED on master since the last report: none (master unchanged).

**Adjudication**
- **NO4: LOW-MEDIUM.** I side with the skeptic over mlro-user's Medium. Rewriting a note needs database access, because no app route updates or deletes one. I keep it above Low for a reason neither role checked: notes are rendered into the customer evidence pack (`evidence.html`, served as HTML and PDF from `routers/customers.py:492` and `:519`). Notes in an evidence pack that can be edited without trace, and whose audit row has no hash, are weaker evidence than signatures, which do record `content_hash` (`manager.py:1240-1243`). This is the same family as SG2.
- **The team's open question, answered:** notes are not in the goAML XML (`grep notes amlkit/reporting/` is empty). They are in the evidence pack, and they go to the opt-in AI STR draft (`routers/reports.py:298-334`, `ai/gemini.py:251-255`, five notes, bodies not truncated). So NO1 also means one 200k-character note can enlarge the PDF and the external Gemini prompt.
- **NO3: LOW, not a defect in itself.** Notes after offboarding are legitimate because the record stays under retention. The gap is only the missing warning.
- **DX1: MEDIUM, raised by the lead, not yet challenged by the skeptic.** It is a missing ongoing-CDD control, not a crash. The periodic review still exists as a backstop, which keeps it below HIGH. The skeptic should challenge it on the next run.
- mlro-user still rates RK1/RK2/TH1/TH4/NT1 High and the skeptic rates DB1/CS-28 High. My ratings stand (only FZ1 is HIGH) because there is no new evidence today.

## 4. Combined assessment
1. Tier 1 is unchanged: FZ1 and the CS-27 look-back. Master has been frozen 35 days, and 34 lead proposals have not landed.
2. Case notes are safe against attack, but they are weak as evidence: no cap, no hash, and the author is stored as a name.
3. The dead-code sweep turned "unused helpers" into one real control gap (DX1) and one unfinished feature family (home-card helpers, unwired AI helpers).
4. The freshness cluster remains the largest structural risk after FZ1.
5. Evidence quality is good. All new claims were reproduced by the lead.

## 5. Corrections I made
Branch `routine/2026-12-28-lead`, built on `routine/2026-12-27-lead` (`git diff origin/master -- amlkit tests` is empty). New files only. No production access, no `/system/*`, no secrets, synthetic data only. Scratch venv from `requirements.txt` + `requirements-dev.txt` + `vulture`, run with `PYTHONPATH=. PATH=/usr/local/bin:/usr/bin:/bin`.
- **Owed from 12-27 (done):** the unreferenced-function sweep. Results are in the new `reports/daily/2026-12-28/lead-deadcode-sweep.md` (vulture 2.16: 243 hits, of which about 45 names have zero references outside their own `def`). The list is categorised: control gaps, test-only, false positives. No code edits. It produced DX1.
- New `repro_lead/no1_no4_case_notes_2026_12_28.py`, exit 0 on `f3c8227`:
  ```
  NO1 stored length=200000; NO3 accepted on status=closed
  NO4 UPDATE allowed: True | triggers on case_notes: [] | audit detail: {"note_id": 1}
  NO6 case_notes columns: ['id', 'org_id', 'customer_id', 'author', 'body', 'created_at']
  evidence.html renders notes: True
  gemini prompt truncates note body: False
  NO1=True NO3=True NO4=True reproduced=True
  exit=0
  ```
- New `repro_lead/dx1_document_expiry_never_written_2026_12_28.py`, exit 0 on `f3c8227`:
  ```
  non-def references to check_document_expiry: []
  writes of documents.expiry_date: []
  DX1 reproduced=True
  exit=0
  ```
- New `scripts/proposals/2026-12-28-lead-no-case-notes-dx1-doc-expiry.md`: HELD, because it changes `cases/manager.py`, `db.py` and the scan-save routes. It proposes a 20k-character cap, `content_hash` and `operator_id` in the audit row, an optional append-only trigger (purge-cascade caveat noted), UX text, and DX1 wiring (store the OCR expiry, run the check on a schedule, show it on the dashboard).
- Not re-run: the 34 earlier `repro_lead/` scripts (master unchanged), the mlro-user drivers, OCR (not needed: DX1 was checked statically).

## 6. Decisions needed from Nadhir
1. **FZ1 (urgent, carried):** choose option 1 or 2, and run a read-only production check for escalated UN/EOCN alerts.
2. **CS-27 look-back (carried):** confirm that a refresh and `rescreen_all` ran after 2026-11-18 14:36 UTC.
3. **DX1 (new):** wire ID-document expiry monitoring (store the OCR expiry, run a scheduled check, show it on the dashboard). Also decide whether an expired ID should open a review task or only appear in a list.
4. **Freshness cluster (carried):** approve the single `load()` design.
5. **Production SMTP (carried):** confirm `AMLKIT_SMTP_HOST`/`AMLKIT_QUOTE_TO` in Cloud Run.
6. **NO (new, small):** approve the note cap plus a hash in the audit row (one function). Decide whether `case_notes` gets an append-only trigger.
7. **SL, AP, FB (carried):** as on 12-27.
8. **Routine cadence (carried, 4 days):** run weekly, plus on any master or PR change, while master is frozen.

## 7. Next run: carried over
- **Owed by the lead:** none new. If master moves, rebuild the venv and re-run all 36 `repro_lead/` scripts.
- **For the skeptic:** challenge DX1 and the dead-code list (in particular, check whether any ID expiry is stored on `customers` or `uaepass_verifications` and surfaced somewhere I missed).
- **Untested:** rendering very long notes in the browser and the PDF; the rendered alert queue (SL4); /apply rate limits at runtime; real unlock and quotation email delivery; plus the 12-23 list.
- **Landing order:** as on 12-25. Put the NO1 cap and hash beside the SL1/SL2 and AP/FB small items; land DX1 after FZ1.

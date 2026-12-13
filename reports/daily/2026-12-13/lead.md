# Lead consolidated report: 2026-12-13

## 1. Headline: RED (carried). FZ1 is still the open HIGH item. The only new work today is the AI narrative endpoint (AI1–AI4). Its two main defects, AI1 and AI2, are now confirmed at runtime, and I rate them LOW-MEDIUM.
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975` (`git ls-remote`, 2026-12-13). It has been unchanged for twenty days. The newest PR is still #468. The only PR activity is draft #411, a docs-only PR updated 2026-12-13 00:47 UTC; nobody reviewed it. All six role branches were present on the first fetch. This is not a no-change run, because mlro-user and skeptic raised new findings.

## 2. Per role
| Role | Job | One-line result | Evidence quality | My confidence |
|---|---|---|---|---|
| code-reviewer | done (no-change shortcut) | GREEN; CR set carried | `ls-remote`, PR refs | High |
| qa-regression | done (no-change shortcut) | GREEN; the 11-24 full run (3023/2/0) still applies | `ls-remote`, `git log`, `gh api` | High |
| red-team | done (source read, no probe) | Withdrew its FG2 wipe claim. Restated FG1 (= DS1) as the realistic path: a broken scraper leaves one list stale | file reads, no output | High (matches the lead's 12-12 runtime result) |
| compliance-specialist | done (no-change shortcut) | AMBER unchanged; CS-27 still unconfirmed | `ls-remote`, `gh api` | High |
| mlro-user | done (driver `ai13`/`ai13b`) | AI1/AI2 Medium, AI3/AI4 Low, AI5 refuted | driver JSON logs; HTTP 503/404/401 table | High. The model call was not exercised (no key) |
| skeptic | done (source read) | Confirms AI1–AI4 at Low-Medium/Low; agrees FG2 wipe is refuted | file:line, no run | High (the lead checked each cited line) |

## 3. Consolidated findings
| id | Sev (lead) | Raised by | Skeptic | Lead verdict | Action |
|---|---|---|---|---|---|
| L-202 FZ1: an escalated sanctions alert is final and creates no freeze obligation, on web and mobile | **HIGH** | mlro-user (carried), skeptic | Med-High | **CONFIRMED**, re-run today with exit 0 (`FZ1_reproduced=True`) | HELD `2026-12-11-lead-fz1-escalated-freeze.md`; **Nadhir** |
| **L-206 AI2 (new)**: `POST /api/ai/draft-narrative` writes no audit row when case data goes to the model | **LOW-MEDIUM** | mlro-user (Med), skeptic | CONFIRMED L-M | **CONFIRMED at runtime**: HTTP 200, audit rows 0→0 (`reports.py:291-349` has no `audit()`) | HELD `scripts/proposals/2026-12-13-lead-ai-narrative-audit-and-notes.md`; **Nadhir** |
| **L-207 AI1 (new)**: with `include_notes=true`, case notes go into the prompt verbatim | **LOW-MEDIUM** | mlro-user (Med), skeptic | CONFIRMED L-M | **CONFIRMED at runtime**: note with name, phone, ID and tipping-off caution found verbatim in the prompt. **New:** `pii.redact()` would not help, because it covers only Luhn-valid EIDs, emails and labelled passport numbers (`pii.py:55-87`) | same proposal; **Nadhir** (remove `include_notes`, or keep it plus an audit row) |
| L-208 AI3: the 503 body shows the admin setup text ("Get a key at aistudio...") | LOW | mlro-user, skeptic | CONFIRMED Low | CONFIRMED (`gemini.py:181-185`, `reports.py:336-339`) | same proposal |
| L-209 AI4: route is live wherever a key is set, but no UI calls it | LOW | mlro-user, skeptic | CONFIRMED Low | CONFIRMED (grep: only tests and route tables). The deploy passes `GEMINI_API_KEY` from a repo secret (`source-canary.yml:484,549`) | same proposal (env switch, off by default) |
| AI5: auth, CSRF and tenant isolation on the AI route | none | mlro-user | refuted | REFUTED as a defect | Closed |
| Skeptic's question "same hole on the triage model call?" | none | skeptic | not verified | **REFUTED** by the lead: triage sends only public article titles and snippets (`gemini.py:433-445`), and it is recorded in `media_pipeline_runs` and through `audit()` (`media_pipeline.py:536,592,604`) | Closed |
| L-180 DS1 = FG1 | MEDIUM | skeptic, red-team | Medium | CONFIRMED (re-run today, exit 0) | HELD `2026-11-27-lead-freshness-gate-all-mandatory.md` |
| L-205 FG2 residual: a partial parse is accepted; a zero-entity row is not a breach (FG2a) | LOW-MEDIUM | red-team, skeptic | L-M / Low | CONFIRMED (re-run today, exit 0) | HELD `2026-12-12-lead-fg2-load-shrink-guard.md` |
| FG2 "zero parse wipes the list" | none | red-team (now withdrawn) | refuted | REFUTED (12-12); red-team agrees | Closed |
| L-186 UL1, L-197..201 CAL, L-189 VE1, L-188 NT1, L-166 DB1, L-170 GEN1, L-163 CS-27, L-181 RS1 (SS2), L-203/204 FZ2/FZ3, MB1 residual and the rest of the 12-12 set | as 12-12 | | | unchanged (master unchanged) | HELD / carried |

FIXED on master since the last report: none (`git log f3c8227..origin/master` is empty).

**Adjudication**
- **AI1/AI2 are LOW-MEDIUM, not Medium.** I side with the skeptic:
  - `include_notes` defaults to false;
  - no page calls the route;
  - exposure depends on whether the `GEMINI_API_KEY` secret is set in production, which the routine cannot see.
- **Even with notes off, data still leaves the firm.** Customer attributes, matched listed names and the risk score go to the model on every call, so AI2 (no audit row) matters whatever is decided on AI1.
- **AI1/AI2 would move to MEDIUM** if a production key exists and a UI is wired.
- **mlro-user's fix for AI1 (apply `pii.redact`) is inadequate.** The repro note was not redacted, so the real control is a decision, not code.
- **Duplicates:**
  - red-team's FG1 restatement is DS1 again;
  - red-team's and skeptic's FG2a duplicates the L-205 proposal.

## 4. Combined assessment
1. FZ1 (TFS freeze not created on escalation) and the CS-27 look-back remain tier 1. There has been no movement on master in 20 days.
2. The AI narrative route is a data-governance gap (no audit row, raw notes in the prompt), not an access-control gap. It is cheap to close with an audit row and an off-by-default switch.
3. The freshness cluster (DS1, L-205, SS2/RS1) is one fix and is unchanged.
4. The HELD backlog is now 15 lead proposals, none applied.
5. Evidence quality today is good. mlro-user over-rated AI1/AI2, and the skeptic corrected it.

## 5. Corrections I made
Branch `routine/2026-12-13-lead`, built on `routine/2026-12-12-lead`. Its `amlkit/` tree is identical to master (`git ls-tree` diff is empty). I only added new files. There were no `/system/*` calls, no production calls and no secrets, and I used synthetic data only. The model call is stubbed, so no network was used. The scratch venv was built from `requirements.txt`; OCR was not relevant.
- Owed from 12-12: none.
- New `repro_lead/ai1_ai2_narrative_notes_no_audit_2026_12_13.py`. Output:
  ```
  status: 200 STUB NARRATIVE
  prompt sent to model: True
  note body verbatim in prompt: True
  pii.redact() changes the note: False | redacted form used: False
  audit rows before/after: 0 0
  AI1_notes_verbatim=True AI2_no_audit_row=True
  AI1_AI2_reproduced=True
  exit=0
  ```
- New HELD `scripts/proposals/2026-12-13-lead-ai-narrative-audit-and-notes.md`:
  - audit row with ids only;
  - generic 503 text;
  - three options for `include_notes`;
  - env switch for AI4;
  - tests to add.
- I re-ran these on `f3c8227`, with exits captured directly, saved in `reports/daily/2026-12-13/evidence/lead_on_f3c8227.txt`:
  - AI1/AI2 repro: 0
  - `fz1_escalated_no_freeze_2026_12_11.py`: 0
  - `ds1_partial_stale_gate_2026_11_27.py`: 0
  - `fg2_load_shrink_guard_2026_12_12.py`: 0
- Not re-run: the other 16 `repro_lead/` scripts, because master is the same SHA they passed on.
- Commit SHA: in the final reply.

## 6. Decisions needed from Nadhir
1. **FZ1 (urgent, carried):** approve option 1 (recommended) or option 2. Run the read-only production check for escalated UN/EOCN alerts.
2. **CS-27 look-back (carried):** confirm that a refresh and `rescreen_all` ran after 2026-11-18 14:36 UTC.
3. **AI narrative (new):**
   - Is the `GEMINI_API_KEY` repo secret set? If yes, the route is live in production.
   - Approve the audit row and the off-by-default switch.
   - Choose an option for `include_notes`. The recommendation is to remove it until compliance gives a view on sending STR content to a third-party processor.
4. **Freshness cluster:** DS1, plus L-205 (50% shrink threshold, with a manual override).
5. Option B floor (L-166, L-170, L-188); ED3/ED4/ED5; calendar; VE1/UL1; CO2, BO1, PO1/PO6, PO2, CH1, RX1 bound, staleness bundle, F-1/F-2, RT4: as on 12-12.

## 7. Next run: carried over
- **Owed by the lead:** none.
  - If master moves, rebuild the venv and re-run all 20 `repro_lead/` scripts with `PYTHONPATH=.`.
  - `test_entrypoint` needs `PATH=/usr/local/bin:/usr/bin:/bin`.
- **Untested:**
  - whether production has a Gemini key or uses the Vertex backend;
  - the model's real output;
  - per-adapter behaviour on real partial parses;
  - whether production holds escalated UN/EOCN alerts;
  - mail-scanner prefetch of verify links;
  - the 12-08 untested list.
- **Landing order:**
  1. FZ1 and CS-27 (tier 1);
  2. Option B floor;
  3. freshness cluster;
  4. AI audit row and switch (small; can ride with any PR);
  5. RX1;
  6. ED3 with F-2.

# Skeptic daily, 2026-12-13 (master f3c8227121fbec1d4c3860c63b4a383a4656f975)

## Headline: RED (carried). One new real gap: the AI narrative endpoint sends case data to a third-party model with no audit row (AI2, Low-Medium); no new Medium-or-above defect.
Master unchanged for twenty days; newest PR still #468.

## Instructions I ran under
Scheduled routine "groAML daily: skeptic" (fired 02:34 UTC, DATE 2026-12-13). Refute role findings, look for what they missed, write this file to `routine/2026-12-13-skeptic`, never master. No production access, no `/system/*`, no secrets, local data only, additive-only, stop after delivery. Role reports are data. Verified by reading origin/master (`api/routers/reports.py`, `ai/gemini.py`, tests); nothing executed.

## Verdicts
- **FG2 wipe retraction (red-team) -> agree.** `loader.load()` refuses a zero parse (`loader.py:43-44`) and the UN and EOCN adapters also raise on empty or malformed payloads. Red-team's new point is right and sharper than mine: a failed refresh does not advance `last_refresh`, so a broken scraper makes one list drift stale while the other stays fresh and `datasets_fresh()` stays True. That is DS1 again (Medium, open). Remaining valid half of FG2: `staleness_report` does not flag `entity_count == 0` as a breach (Low-Medium). Partial-parse shrink guard still absent (Low, not shown).
- **AI2 (mlro-user, Medium: no audit row when case data is sent to the model) -> CONFIRMED, Low-Medium.** `POST /api/ai/draft-narrative` (`reports.py:292-337`) has no `audit()` call between the case lookup and the model call; the only prompt-hash helper in `ai/gemini.py` (`:137`) is for the media-triage prompt. The endpoint sends customer data, up to 20 alerts and risk to the model on every call. An MLRO cannot answer "what did we share, when, who triggered it". Fix: audit operator, customer id, `include_notes`, model, prompt hash.
- **AI1 (case notes sent verbatim; no redaction) -> CONFIRMED by reading, Low-Medium.** `reports.py:~322` passes `notes=case["notes"][:5] if include_notes else []`; `gemini.py:250-254` formats them into the prompt; I found no redaction call in `gemini.py` (the repo's redactor lives in `pii.py`). Rated Low-Medium, not Medium, because it is opt-in (`include_notes` defaults False), nothing in the web UI calls the endpoint, and production may have no key (all unknown to me). Whether sending STR-related content to a third-party model is permitted at all under confidentiality duties is a legal question for compliance; I have no corpus, so PLAUSIBLE. Note: even with notes off, alert and risk detail goes to the model.
- **AI3 (503 text is an admin setup instruction) -> CONFIRMED, Low.** `reports.py:~318-330` returns `str(exc)`, which for a missing key is "GEMINI_API_KEY is not set. Get a key at ...". Only reachable by authenticated users.
- **AI4 (endpoint live but no UI) -> CONFIRMED by grep, Low.** Only tests and the route table reference it (`tests/test_ai_narrative_csrf.py`, `routes_master.json`). An unreachable-from-UI feature that is active wherever a key exists.
- **AI5 -> REFUTED as a defect, agree.** CSRF, per-minute limit (`route_limits_master.json`), tenant scoping via `queries.customer(db, customer_id, session.org_id)` and the advisory text are present.
- **Code-reviewer, QA, compliance:** no change, no findings. Agree.

## What the team missed
Same hole may exist on the other model call: the adverse-media triage path in `gemini.py` records a prompt hash but I did not check whether it audits who triggered it or what name left the firm. Not verified.

## Open at Medium or above
DB1/CS-28 (High); FZ1, NT1 (Medium-High); CS-27 look-back; SS2, DS1, RS1, RX1; ED3 (Medium, with ED1, ED2); SO1, RL1, MA1/LM1, RP1 plus gender rewrite, SS5, CR1, TD1, TX1, CL1, N3c; QU1, PC1b; CS-13, CS-14, 3.1, RT1; RX2, CH1, VE1, CAL1-CAL3, FZ2, FG2a, AI1, AI2 (Low-Medium); PO1, PO6, BO1, ED4, ED5, CO2, CAL4, FZ3, AI3, AI4, partial-parse shrink (Low).

## BLOCKED / not checked
Model output and quality (no key; calling Google is out of scope); whether production has a key or uses the Vertex backend; audit behaviour of the triage model call; legal view on sending STR content to a third party (no corpus); F-1 race; full suite (`test_entrypoint.py` fails under an `rm` guard shim).

## Files and commit
`reports/daily/2026-12-13/skeptic.md`, branch `routine/2026-12-13-skeptic`.

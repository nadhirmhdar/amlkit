# HELD proposal (lead, 2026-12-13): AI narrative endpoint, AI1-AI4

Status: **HELD for Nadhir**. This changes route logic, so it is not applied by the routine.
Master: `f3c8227121fbec1d4c3860c63b4a383a4656f975`.
Repro: `repro_lead/ai1_ai2_narrative_notes_no_audit_2026_12_13.py`. It exits 0 while the defect is present. It uses no network, because the model call is stubbed.

## Findings (lead verified)
- **AI2**: `POST /api/ai/draft-narrative` (`amlkit/api/routers/reports.py:291-349`) never calls `audit()`. Repro: HTTP 200 with audit rows before/after = 0/0.
- **AI1**: with `include_notes=true`, note bodies go into the prompt as typed (`ai/gemini.py:250-255`). The repro note, which holds a name, phone, ID number and a tipping-off caution, appears verbatim in the prompt.
  - **`pii.redact()` is not a sufficient fix.** It covers only Luhn-valid Emirates IDs, emails, and passport numbers next to the word "passport" (`pii.py:55-87`). It does not cover names, phone numbers or free text such as "do NOT tell him about the STR". So mlro-user's suggested fix would not have changed the repro note.
- **AI3**: the 503 body is `str(exc)`, which is the admin setup text "GEMINI_API_KEY is not set. Get a key at ..." (`gemini.py:181-185`, `reports.py:336-339`).
- **AI4**: nothing in `amlkit/web/` references the route. It is live wherever a key is set. `source-canary.yml:484,549` passes `GEMINI_API_KEY` from a repo secret, so production has a key if that secret exists. The routine cannot check that (no secrets).
- Not a defect: the adverse-media triage call sends only public article titles and snippets (`gemini.py:433-445`). It is recorded in `media_pipeline_runs` and through `audit()` (`media_pipeline.py:536,592,604`). This closes the skeptic's "same hole on triage?" question.

## Proposed diff (reports.py, inside `ai_draft_narrative`)
```diff
+    import logging
+    from ...db import audit
+    log = logging.getLogger(__name__)  # reports.py has no module logger today
     from ...ai.gemini import GeminiUnavailable, draft_str_narrative, GEMINI_MODEL
+    notes = case["notes"][:5] if include_notes else []
+    alerts = case["alerts"][:20]
+    sent = {"customer_id": customer_id, "include_notes": include_notes,
+            "note_ids": [n.get("id") for n in notes], "alert_ids": [a.get("id") for a in alerts],
+            "model": GEMINI_MODEL}
     try:
         narrative = draft_str_narrative(
-            customer=case["customer"],
-            alerts=case["alerts"][:20],
-            risk=case["risk"],
-            notes=case["notes"][:5] if include_notes else [],
+            customer=case["customer"], alerts=alerts, risk=case["risk"], notes=notes,
         )
     except GeminiUnavailable as exc:
+        log.warning("ai narrative unavailable: %s", exc)
         return JSONResponse(
             status_code=503,
-            content={"error": str(exc), "advisory": "AI assistant unavailable."},
+            content={"error": "The AI drafting assistant is not available. Ask your administrator.",
+                     "advisory": "AI assistant unavailable."},
         )
+    audit(db, session.operator_name, "ai.narrative_drafted", "customer", customer_id,
+          sent, org_id=session.org_id)
+    db.commit()
```
Notes on the diff:
- **Audit only after a successful call.** A 503 sends nothing. Exception: if the failure is a Gemini API error after the request was sent (`_call`'s `except` branch), the data has left. If Nadhir wants that case covered too, audit before the call with `outcome` set to `attempted`.
- **The audit records ids, not note text.** The audit log must not become a second copy of the free text.
- **AI1, needs a decision rather than code.** There are three options:
  - (a) Remove `include_notes` entirely (recommended until the legal view below exists).
  - (b) Keep it, MLRO only, with a confirmation flag.
  - (c) Keep it as is, plus the audit.
  
  Redaction alone does not solve AI1.
- **AI4:** add an env switch (`AMLKIT_AI_NARRATIVE_ENABLED`, default off) or wire the route into the report builder with the advisory visible. The switch is the smaller change.

## Tests to add with the fix
- 200 path writes exactly one `ai.narrative_drafted` row with the right `org_id` and no note body in `detail`.
- 503 body does not contain `GEMINI_API_KEY` or a URL.
- After the fix, the repro exits 1.

## Legal question (compliance-specialist, PLAUSIBLE: no corpus)
Is sending STR-related case content to a third-party model processor compatible with the firm's confidentiality duties? No statute is quoted here.

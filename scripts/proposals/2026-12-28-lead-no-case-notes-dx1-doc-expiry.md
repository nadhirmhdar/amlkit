# HELD: case notes (NO1, NO3, NO4, NO6) and document expiry monitoring (DX1)

Master `f3c8227`. HELD: every change below touches `cases/manager.py`, `db.py` or a route, which the lead may not edit.

## NO1: cap note size (LOW)
`cases/manager.py:1262` (`add_case_note`) checks only "not empty". Both web (`routers/customers.py:639-653`) and mobile (`mobile.py:1041`) call it, so one cap covers both.
```diff
+MAX_CASE_NOTE_CHARS = 20_000
 def add_case_note(...):
     body = (body or "").strip()
     if not body:
         raise ValueError("a case note cannot be empty")
+    if len(body) > MAX_CASE_NOTE_CHARS:
+        raise ValueError(f"a case note is limited to {MAX_CASE_NOTE_CHARS:,} characters; attach longer material as a document")
```
The cap also matters because notes are rendered into the evidence pack (`evidence.html`, HTML + PDF, `routers/customers.py:492/519`) and, opt-in, sent untruncated to the AI STR draft (`ai/gemini.py:251-255`, five notes). Add `[:2000]` per body in that prompt.

## NO4 + NO6: integrity and authorship (LOW-MEDIUM)
Follow the signatures precedent (`manager.py:1240-1243` audits `content_hash`):
```diff
-        audit(conn, author, "case_note.add", "customer", customer_id,
-              {"note_id": cur.lastrowid}, org_id=org_id)
+        audit(conn, author, "case_note.add", "customer", customer_id,
+              {"note_id": cur.lastrowid,
+               "content_hash": hashlib.sha256(body.encode()).hexdigest(),
+               "operator_id": operator_id}, org_id=org_id)
```
Optional, needs a migration: `CREATE TRIGGER case_notes_no_update BEFORE UPDATE ON case_notes BEGIN SELECT RAISE(ABORT,'case notes are append-only'); END;` (and `no_delete`, except the purge path deletes via customer `ON DELETE CASCADE`, which a BEFORE DELETE trigger would block; check `purge_expired` first). Add `operator_id` column (nullable, additive) for NO6.

## NO2 / NO3: UX (LOW)
Template text under the form: "Notes are permanent. To correct one, add a new note that refers to it." On a closed customer, show "This customer is closed; the note will be added to the retained file." Do not block (post-offboarding notes are legitimate).

## DX1: ID-document expiry is never monitored (MEDIUM, new)
`documents.expiry_date` (migration `db.py:1165`) has no writer anywhere; `check_document_expiry` (`manager.py:2738`) has no caller. OCR computes `expiry_date` and `check_expiry` at scan time (`cases/ocr.py:306/342`) and stops there. Effect: a passport or Emirates ID that expires after onboarding is never flagged, so the "keep CDD documents up to date" control rests entirely on the periodic review.
Proposed:
1. When a scanned ID is saved as a document, write the OCR `expiry_date` to `documents.expiry_date` (web + mobile scan-save paths).
2. Call `check_document_expiry` from the existing hourly scheduler job (or a new `/system/check-document-expiry`, bearer `SCHEDULER_SECRET`) and surface `expired`/`expiring_soon` on `/dashboard` and the customer page.
3. Test: scan-save stores the date; an expired document appears on the dashboard.
Decision for Nadhir: whether expiry should also raise a review task or only a dashboard list.

Repros: `repro_lead/no1_no4_case_notes_2026_12_28.py`, `repro_lead/dx1_document_expiry_never_written_2026_12_28.py` (both exit 0 on `f3c8227`).

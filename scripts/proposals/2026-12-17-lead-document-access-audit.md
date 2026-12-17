# HELD proposal (lead, 2026-12-17): customer document access audit and evidence-pack hygiene

Status: **HELD for human review** (touches route logic in `amlkit/api/mobile.py` and the `documents` schema). Not applied.
Base: master `f3c8227121fbec1d4c3860c63b4a383a4656f975`.
Findings: DC1 (Medium-Low), DC2 (Low-Medium), DC3 (Low), DC4 (Low / policy), DC5 (Low). Raised by mlro-user 2026-12-17, verdicts from the skeptic, runtime repro `repro_lead/dc1_dc4_document_download_unaudited_2026_12_17.py` (exit 0 = still present).

## Evidence
- `amlkit/api/mobile.py:1280-1299` `api_customer_download_document` returns the blob with no `audit()` call; upload audits `document.upload` at `:1265`.
- Repro output: audit rows before/after download `7 7`; only `document.upload` exists; upload after `close_relationship(reason='str_filed')` → 200.
- There is no web document upload or download route (`grep documents amlkit/api/routers/` → none), so the mobile API is the only surface. Web gap is a product question, not part of this diff.

## Proposed diff (DC1, the only part I recommend landing now)
```diff
@@ def api_customer_download_document(customer_id: int, doc_id: int, db: DB, session: Session):
-    row = db.execute(
-        "SELECT filename, stored_path FROM documents WHERE id=? AND customer_id=? AND org_id=?",
+    row = db.execute(
+        "SELECT filename, stored_path, sha256, doc_type FROM documents WHERE id=? AND customer_id=? AND org_id=?",
         (doc_id, customer_id, session.org_id),
     ).fetchone()
@@
     except Exception as exc:
         raise HTTPException(status_code=502, detail=f"Storage error: {exc}") from exc
+    from ..db import audit
+    audit(db, session.operator_name, "document.download", "document", doc_id,
+          {"customer_id": customer_id, "doc_type": row["doc_type"], "sha256": row["sha256"]},
+          org_id=session.org_id)
+    db.commit()
     return Response(
```
Audit only after a successful read (a 404/502 is not an access). Test to add (`tests/test_mobile_documents.py` or nearest existing file): upload, download, assert exactly one `document.download` row with the operator's name and `org_id`; a cross-org download stays 404 and writes no row.

## Options that need Nadhir's decision (not in the diff)
- **DC2 superseded marker:** additive columns `documents.superseded_by INTEGER NULL REFERENCES documents(id)`, `superseded_at`, `superseded_reason`; a `POST .../documents/{doc_id}/supersede` (audited). Never delete (retention). List response gains `uploaded_by` and `size` (needs `documents.uploaded_by`, `size_bytes` columns; the actor is already in the audit row).
- **DC3 `doc_type`:** a fixed vocabulary (`passport`, `emirates_id`, `trade_licence`, `proof_of_address`, `source_of_funds`, `other`) with a 40-char cap, 422 otherwise. Jinja autoescape covers rendering; this is data quality.
- **DC4 upload after close:** either refuse (409) unless MLRO, or accept with a `post_exit` flag in the audit detail. A late STR-related document is a legitimate reason to add after exit, so I lean towards accept-and-flag, not refuse.
- **DC5 duplicate:** warn (not refuse) when the same `sha256` already exists for the customer.

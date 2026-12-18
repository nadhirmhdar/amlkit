# HELD proposal (lead, 2026-12-18): signatures and case notes, integrity (SG1–SG4)

Status: **HELD for Nadhir's review**. Nothing here is applied. Master `f3c8227`.
Repro: `repro_lead/sg2_signature_row_mutable_2026_12_18.py` (exit 0 = defect present).

## Facts (verified on master)
- `amlkit/cases/manager.py:1183-1245` `record_signature`: requires non-blank purpose,
  statement and signer_name only; `signer_role` is free text; `signed_by` = operator.
  The hash is over purpose, statement and signer_name (`:1218-1220`). The docstring
  (`:1205-1208`) says it is an audit-trail acknowledgment, not a legal e-signature.
- `:1240-1243` writes `signature.record` to `audit_log` with `content_hash`. `audit_log`
  is trigger-protected (`db.py:873`, `:879`), so a signature edit **is detectable** by
  comparing the row with the audit row. No code does that comparison.
- `:1247-1278` `add_case_note`: the audit row carries `note_id` only, **not the body or a
  hash**. An edited case note therefore cannot be detected from the audit log. The skeptic's
  mitigation covers signatures, not notes.
- `db.py:486` `case_notes` and `:715` `signatures`: no triggers. Repro output:
  `triggers on signatures/case_notes: []`; both UPDATEs succeed.
- Both tables `ON DELETE CASCADE` from `customers` (`:489`, `:718`). The retention purge
  relies on that, so a DELETE trigger must not block the purge (see option A).

## Proposed changes (smallest first)
A. **Append-only triggers on UPDATE (not DELETE)** for `signatures`, `case_notes` and
   `documents`, in `SCHEMA` and as an idempotent `CREATE TRIGGER IF NOT EXISTS` in the init
   pass, modelled on `audit_no_update`:
   ```sql
   CREATE TRIGGER IF NOT EXISTS signatures_no_update BEFORE UPDATE ON signatures
   BEGIN SELECT RAISE(ABORT, 'signatures are append-only'); END;
   CREATE TRIGGER IF NOT EXISTS case_notes_no_update BEFORE UPDATE ON case_notes
   BEGIN SELECT RAISE(ABORT, 'case notes are append-only'); END;
   ```
   Leave DELETE alone so `purge_expired()`'s customer cascade still works. Before landing,
   check with `grep -n "UPDATE signatures\|UPDATE case_notes\|UPDATE documents" amlkit/` that
   no code path updates these rows (none found for signatures/case_notes on 12-18;
   documents not checked).
B. **Audit the note body hash**: in `add_case_note`, add
   `"body_sha256": hashlib.sha256(body.encode()).hexdigest()` to the audit detail. One line,
   brings notes up to the signatures' standard.
C. (Policy, SG1) add an optional `evidence_document_id` / "signed on behalf, evidence
   attached" field, or show "typed by <operator>" next to the signer name on the case file.
D. (SG3/SG4, nits) warn on an identical signature (same hash, same customer) and cap note
   length (e.g. 20,000 characters) on web and mobile.

## Test to add with A/B
`tests/test_signatures.py::test_signature_and_note_rows_are_append_only`: record a
signature and a note, assert `UPDATE` raises `sqlite3.IntegrityError`/`DatabaseError`, assert
`purge_expired(dry_run=False)` on an expired closed customer still deletes both rows, and
assert the `case_note.add` audit detail carries `body_sha256`.

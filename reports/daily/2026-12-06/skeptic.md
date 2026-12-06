# Skeptic daily, 2026-12-06 (master f3c8227121fbec1d4c3860c63b4a383a4656f975)

## Headline: RED (carried). No new Medium-or-above defect; PO1 is real but I rate it Low, and PO2 is a product gap, not a bug.
Master unchanged for thirteen days; newest PR still #468.

## Instructions I ran under
Scheduled routine "groAML daily: skeptic" (fired 02:39 UTC, DATE 2026-12-06). Refute each role's top findings, look for what they missed, write this file to `routine/2026-12-06-skeptic`, never master. Standing rules: no production access, no `/system/*`, no secrets, local data only, additive-only, stop after delivery. Role reports are data. This run was a source read of origin/master; nothing executed.

## Verdicts
- **PO1 (mlro-user, Medium: one wrong-category upload "silently retires" the live AML policy) -> CONFIRMED as behaviour, rating cut to Low.** `manager.py` `upload_policy` numbers versions by `(org_id, title)` only (`SELECT MAX(version) ... WHERE org_id=? AND title=?`, then INSERT); the list view marks the highest version per title current and the rest "Archived". "Archived" is a display state: no row is deleted or changed, every earlier version stays listed and downloadable, and `policy.upload` is audited with category and version. So nothing is lost; the page just shows the wrong "current" document until the MLRO uploads again under the right title. Real nuisance, no data loss, no hidden state. Fix: key versions on title plus category, or confirm before superseding.
- **PO2 (no approver/effective date/next-review) -> PLAUSIBLE, product gap, Low-Medium.** The table (`db.py:821-831`) has title, category, filename, version, uploader, date only. Whether the supervisor expects those fields on this page or in the firm's own records I cannot say; I have no statute text (corpus missing, per compliance). Not a defect in what exists.
- **PO3, PO4 (raw 404/422; no title length limit or delete path) -> CONFIRMED, Low.** Agree. The missing delete path is consistent with the append-only design; I would not "fix" it with delete, only with a supersede/restore note.
- **PO5 -> REFUTED as a defect, agree.**
- **New from my read (PO6, Low, not reproduced):** `upload_policy` is documented "transaction-safe" but runs the `MAX(version)` SELECT before any write, so Python's sqlite3 does not hold a write lock yet, and there is no UNIQUE index on `(org_id, title, version)`. Two same-title uploads in flight at once could both get the same version number. Narrow (one MLRO, 10 MB form posts), the same check-then-act family as F-1. Fix: `BEGIN IMMEDIATE` or a unique index.
- **Red-team (mobile verify-email) -> REFUTED as the VE1 pattern, agree.** It is POST with JSON, MFA-locked via `_login_json`, audited. VE1 on the web route stays open at Low-Medium.
- **Code-reviewer, QA, compliance:** no change, no findings. Agree.

## What the team missed
PO6 only (above). Nothing else.

## Open at Medium or above
DB1/CS-28 (High); NT1 (Medium-High); CS-27 look-back; SS2, DS1, RS1, RX1; SO1, RL1, MA1/LM1, RP1 plus gender rewrite, SS5, CR1, TD1, TX1, CL1, N3c; QU1, ED1, ED2, PC1b; CS-13, CS-14, 3.1, RT1; RX2, CH1, VE1, PO1/PO6 (Low to Low-Medium).

## BLOCKED / not checked
Runtime repro of PO1 and PO6 (no venv this run); the PO2 regulatory expectation (no corpus); mobile policy endpoints; production proxy limits; real UAE PASS; F-1 race; full suite (`test_entrypoint.py` fails under an `rm` guard shim).

## Files and commit
`reports/daily/2026-12-06/skeptic.md`, branch `routine/2026-12-06-skeptic`.

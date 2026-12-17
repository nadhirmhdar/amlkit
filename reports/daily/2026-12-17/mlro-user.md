# mlro-user report, 2026-12-17

**Headline: AMBER.** master is unchanged. Document upload is safe against bad files and cross-tenant access, but evidence handling has gaps an auditor would notice: downloads are not logged, there is no delete or replace, and uploads are accepted on a closed customer.

## Instructions I ran under
Routine "groAML daily: mlro-user". Local seeded instance only. No production, no /system/*, no secrets, additive-only. Report goes to branch `routine/2026-12-17-mlro-user`, never master. After delivery I stop: no polling, no CI re-checks, no reminders.

## Base
origin/master = `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged since 11-25. Highest PR ref still 468. Shortcut applied: one new workflow, customer evidence documents on the mobile API (`doc17`, log in `mlro-user-evidence/log_doc17.json`).

## What I did
Onboarded a customer, then uploaded, listed and downloaded documents as an officer.

| Step | Result |
|---|---|
| PNG as passport; PDF as trade_licence | 200, sha256 returned |
| Same file uploaded twice | 200 both times, no duplicate warning |
| .docx (a trade licence copy someone might send) | 400, "Allowed types: PDF, PNG, JPEG" |
| PDF bytes named .png | 400, content/extension mismatch caught |
| 11 MB PDF | 413, 10 MB limit |
| `doc_type` = `<script>alert(1)</script>` | 200, stored as is |
| List documents | id, type, filename, sha256, date; no uploader, no size |
| Download | octet-stream, attachment, nosniff |
| Audit rows before and after a download | 4 and 4, so downloads are not logged |
| Document routes in the API | upload, list, download only |
| Other organisation downloads the file | 404 |
| Customer closed (reason `str_filed`), then upload | 200 accepted |

## Findings
- **DC1, CONFIRMED, medium.** Document downloads leave no audit row, though uploads do. Policy and audit-export downloads are logged, so this is inconsistent. For identity documents of customers, who viewed them is exactly what a regulator or a privacy complaint asks.
- **DC2, CONFIRMED, medium.** No delete, replace or "superseded" marker on mobile. A wrong passport scan stays in the pack forever beside the right one, and the pack has no uploader or size column to tell them apart. (Consistent with retention rules; but the MLRO needs a "superseded" flag.)
- **DC3, CONFIRMED, low.** `doc_type` is free text with no list or length cap. The script string was stored; I only checked the API response, not how the web page renders it.
- **DC4, CONFIRMED, low.** A document can be added to a customer after the relationship is closed. The upload is audited, but the pack changes after the exit date and retention clock start.
- **DC5, CONFIRMED, low.** Same file twice gives no duplicate warning, and the list has no uploader name.
- **DC6, CONFIRMED, low.** Only PDF/PNG/JPEG allowed. Reasonable, but the error does not tell a user to convert Word or Excel files, and the web side was not checked for the same limits.
- **DC7, REFUTED.** Magic-byte vs extension check, size limit, nosniff, attachment-only download and tenant isolation all hold.

## Still open, most important first
FZ1 and NT1 (high). Then RA1, KY1, KY2, KY4, ED3, CAL1–CAL3, PO1, CH1, FZ2, MB1, AI1, AI2, LV1, and the long standing list from earlier reports (UBO1b, QU1/QU2, EX1–EX3, CL1/CL2, TX1–TX3, SO1, RL1–RL3, RP1/RP2, MA1/MA2, RT1/RT2, CR1–CR3, SU1, DB1–DB3, EV1/EV2/EV4, SL1, SL2, F4, TA2, TA3, E2–E5, LN1, SE2, PR5, HP2, HP5, SS2, RS1, MS2, RT4–RT6, RX1, RX2, RX4, RX6, RX8, CH3, NT2, AU2, AU3, PO2–PO4, ED4, ED5, CO2, CAL4, FZ3, AI3, AI4, LV2, RA2, KY3, KY5).

## BLOCKED / not checked
- Web-side upload and its rendering of `doc_type` (I did not find the web upload route; only the mobile API was driven).
- Malware scanning of uploads, and files stored in cloud storage (local storage only).
- Rate limiting (driver disables it), goAML XSD validation, adverse media (GDELT), tesseract OCR, SMTP, HSTS and payment sign-up. `/system/*` and production: not touched.

## Files
`reports/daily/2026-12-17/mlro-user.md`, `mlro_user_drive.py`, `mlro-user-evidence/`.

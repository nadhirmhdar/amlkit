# mlro-user report, 2026-12-13

**Headline: AMBER.** master is unchanged. The AI STR-narrative endpoint is access-controlled and degrades safely, but it can send free-text case notes to Google without redaction, leaves no audit row of what left the firm, and no page in the app uses it.

## Instructions I ran under
Routine "groAML daily: mlro-user". Local seeded instance only. No production access, no /system/* calls, no secrets, additive-only. The report goes to branch `routine/2026-12-13-mlro-user`, never master. After delivery I stop completely: no polling, CI re-checks or self-scheduled reminders.

## Base
origin/master = `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged since 11-25. Highest PR ref is still 468. Shortcut applied: one workflow I had not touched, `POST /api/ai/draft-narrative` (AI-drafted STR narrative via Gemini). No API key is set locally, so the model call itself is not exercised.

## What I did (driver modes `ai13`, `ai13b`; evidence in `mlro-user-evidence/log_ai13.json`, `log_ai13b.json`)
I onboarded a customer, added a case note ("Spoke to client... do NOT tell him about STR"), and called the endpoint as MLRO, officer, a second org and anonymously. I also read what the code puts in the prompt.

| Check | Result |
|---|---|
| MLRO and officer, no key configured | 503 `{"error": "GEMINI_API_KEY is not set. Get a key at https://aistudio.google.com/apikey...", "advisory": "AI assistant unavailable."}` |
| Unknown customer id | 404 |
| Org 2 for org 1's customer | 404 |
| Bad CSRF token; anonymous | 401, 401 |
| Rate limit | 5 per minute declared (my driver disables the limiter) |
| Audit rows after the calls | none for the AI request (actions seen are onboarding, screening, risk, login, MFA, profile) |
| Where in the app it is used | nowhere: no template, script or other route refers to it, and the report builder page has no AI button or advisory text |
| Prompt content (from code) | customer reference, type, nationality, sector, delivery channel, onboarding date; per alert the matched listed name, score and status; the risk score, rating and EDD flag; and, if `include_notes` is true, up to 5 case notes (author, date, body) verbatim |

## Findings
- **AI1, CONFIRMED, medium.** With `include_notes` set, free-text case notes go to the Gemini API as typed. Notes are where officers write names, phone numbers, ID numbers and tipping-off cautions (my test note contains all three). The app has a PII redactor (`pii.redact`, used on the audit export) but does not apply it to the prompt. The privacy page says optional AI features call "the named third-party API", but a firm's own data-protection and STR-confidentiality duties are heavier than that sentence.
- **AI2, CONFIRMED, medium.** No audit row is written when case data is sent to the model: no who, when, which customer, which notes, which model. An MLRO asked "what did you share with a third party about this STR?" has no record. Suggested fix: audit each call with operator, customer id, `include_notes`, model and prompt hash (the triage code already records a prompt hash).
- **AI3, CONFIRMED, low.** The 503 message shown to users is the operator's setup instruction ("Get a key at aistudio.google.com"). An MLRO sees configuration advice meant for an administrator.
- **AI4, CONFIRMED, low.** The endpoint is reachable and tested but nothing in the web UI calls it, so the feature is invisible to users while still being live where a key is set. Either wire it into the report builder with the "AI-generated draft, MLRO must review" advisory visible, or leave it off in production.
- **AI5, REFUTED as a defect.** Authentication, CSRF, tenant isolation and the degraded state work as intended; the advisory text is returned with every successful draft.

## Still open and most important
**FZ1 (high, 12-11/12-12), NT1 (high, 12-05).** Then ED3, CAL1–CAL3, PO1, CH1, FZ2, MB1.

Others, not re-verified today: UBO1b, QU1/QU2, EX1–EX3, CL1/CL2, TX1–TX3, SO1, RL1–RL3, RP1/RP2, MA1/MA2, RT1/RT2, CR1–CR3, SU1, DB1–DB3, EV1/EV2/EV4, SL1 (PLAUSIBLE), SL2, F4, TA2, TA3, E2–E5, LN1, SE2, PR5, HP2, HP5, SS2, RS1, MS2, RT4–RT6, RX1, RX2, RX4, RX6, RX8, CH3, NT2, AU2, AU3, PO2–PO4, ED4, ED5, CO2, CAL4, FZ3.

## BLOCKED / not checked
- The model's actual output and quality (no key; calling Google is outside local-only rules).
- The Vertex backend, the data-residency setting, and whether production has a key set.
- Rate limiting (my driver disables the limiter); goAML XSD validation; adverse media (GDELT network); tesseract OCR success path; SMTP; HSTS and payment sign-up.
- `/system/*` endpoints: not called, per the rules.

## Files
`reports/daily/2026-12-13/mlro-user.md`, `mlro_user_drive.py`, `mlro-user-evidence/`.

# mlro-user report, 2026-12-05

**Headline: RED.** master is unchanged, but in today's walk an exact name plus exact date of birth match against a UN-listed person was silently dropped whenever the customer's declared nationality differed from the listed country (AE or US against IR), with "Risk rating: low" and no alert.

## Instructions I ran under
Routine "groAML daily: mlro-user". Local seeded instance only. No production access, no /system/* calls, no secrets, additive-only. The report goes to branch `routine/2026-12-05-mlro-user`, never master. After delivery I stop completely: no polling, CI re-checks or self-scheduled reminders.

## Base
origin/master = `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged since 11-25. Highest PR ref is still 468. Shortcut applied: one new workflow (audit log and export), plus a follow-up on something I noticed.

## What I did (driver modes `audit05`, `audit05b`, `nat05`, `nat05b`; evidence in `mlro-user-evidence/`)
**Audit trail view and CSV export (new today).** I onboarded three customers (a formula-injection name, free text containing an email, an Emirates ID and a passport number, and an exact UN-list name), then used `/audit` and `/audit/export` as MLRO, as officer and anonymously.

| Check | Result |
|---|---|
| Anonymous `/audit`, `/audit/export` | 303 to /login |
| Officer `/audit`, `/audit/export` | 303 to `/` (MLRO only) |
| Export | 200 `text/csv`, `audit_log.csv`, header timestamp/action/user/object_type/object_id/detail; 18 rows = 18 DB rows |
| Formula cell | the name is inside JSON text starting with `{`, so no cell begins with `=` |
| Raw email / Emirates ID / passport number in export | none (redacted) |
| Export recorded in the trail | yes, `export.audit_csv` is written after the file is built, so the export does not contain its own row (DB 18 to 19) |
| Order | newest first |
| Export ignores `?limit=` | yes, always the full log |

**Follow-up: hit dropped on onboarding.** On the audit run, the exact UN name onboarded with nationality AE returned "Onboarded. Risk rating: low." I reran with the same name and DOB (1968-01-01, same as the listing):

| Declared nationality | Onboarding result |
|---|---|
| IR | MATCH FOUND, alert raised |
| (blank) | MATCH FOUND, alert raised |
| AE | no alert, "low" |
| US | no alert, "low" |
| AE, DOB blank | no alert, "low" |
| AE, DOB 1969 | no alert, "low" |

Ad-hoc `/screen` with the same name and DOB behaves the same way: country IR or blank gives 1 match; country AE or US gives "no match".

## Findings
- **NT1, CONFIRMED locally, high.** The country on the customer (or on `/screen`) works as a hard filter: an exact name match to a UN-listed person is discarded if the declared nationality does not equal the listed country. A listed person routinely holds a second passport or nationality, so this is the case the screen exists to catch. The screen reports "no match" or "low" with no hint that anything was suppressed, so the MLRO has nothing to review. This matches the shape of the #464 change (ISO-code country comparison) but I can only observe behaviour, not intent. Suggested fix: use country only to reduce or rank, never to remove, an exact or near-exact name hit; at minimum raise an alert when name is exact and DOB matches.
- **NT2, PLAUSIBLE, medium.** Real list entries often carry several countries or nationalities, which would reduce the impact in production. My seed has one country per entity, so I cannot say how often this fires on real data. I am not asking for production access; the team could check by rescreening a test set of listed persons with a mismatched nationality.
- **AU1, REFUTED as a defect.** Audit access control, completeness, redaction and formula escaping all behave as expected.
- **AU2, PLAUSIBLE, low.** The audit page has no filter, search or visible pager, and the export is always the whole log. With 18 rows that is fine; at production volume (an MLRO looking for one customer's trail) it is a bottleneck. I could not test volume.
- **AU3, not confirmed.** My operator-rename test did not show the new name in the export, so I cannot say whether formula characters in an operator name are escaped in the user column. Left as not checked.

## Open from earlier reports (not re-verified today)
UBO1b, QU1/QU2, EX1–EX3, CL1/CL2, TX1–TX3, SO1, RL1–RL3, RP1/RP2, MA1/MA2, RT1/RT2, CR1–CR3, SU1, ED1/ED2, DB1–DB3, EV1/EV2/EV4, SL1 (PLAUSIBLE), SL2, F4, TA2, TA3, E2–E5, LN1, SE2, PR5, HP2, HP5, SS2, RS1, MS2, RT4, RT5, RT6, RX1, RX2, RX4, RX6, RX8, CH1, CH3.

## BLOCKED / not checked
- goAML XSD validation, adverse media (GDELT network), tesseract OCR success path, SMTP delivery, HSTS and payment sign-up.
- Rate limiting: my driver disables the limiter.
- Audit view at production volume; operator-name formula escaping in the user column (AU3).
- `/system/*` endpoints: not called, per the rules.

## Files
`reports/daily/2026-12-05/mlro-user.md`, `mlro_user_drive.py`, `mlro-user-evidence/`.

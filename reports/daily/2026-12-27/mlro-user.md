# mlro-user report, 2026-12-27

**Headline: AMBER (low).** master is unchanged. The "alerts open more than 30 days" SLA figure ignores alerts waiting for second-person approval, and no page I could reach shows it at all.

## Instructions I ran under
Routine "groAML daily: mlro-user". Local seeded instance only. No production, no /system/*, no secrets, additive-only. Report goes to branch `routine/2026-12-27-mlro-user`, never master. After delivery I stop: no polling, no CI re-checks, no reminders.

## Base
origin/master = `f3c8227121fbec1d4c3860c63b4a383a4656f975`, unchanged since 11-25. Highest PR ref still 468. Shortcut applied: one new workflow, alert ageing and the SLA/KPI numbers (`sla27`, log in `mlro-user-evidence/log_sla27.json`).

## What I did
Onboarded five customers that hit the seeded lists (5 open alerts), had the MLRO propose a dismissal on one (it went to pending_review), backdated one open and the pending_review alert by 45 days in the local database, then read the KPI function, the web pages and the mobile summary.

| Check | Result |
|---|---|
| Alerts older than 30 days | 2 (1 open, 1 pending_review) |
| `dashboard_kpis` `sla_breaches` | 1 (counts status "open" only) |
| `dashboard_kpis` `alerts_closed_7d` | 1, but the only "closed" alert is a proposed dismissal still waiting for approval |
| Pages `/`, `/dashboard`, `/alerts`, pending_review queue | no SLA, breach or ageing text on any |
| Mobile `/alerts/summary` | counts by status and category only; no age or breach figure |
| Code search | `dashboard_kpis` is called only from its own test; no route or template uses it |
| Alert panel | shows a Created timestamp; the queue list shows no age column that I found |

## Findings
- **SL1, CONFIRMED, medium.** The SLA figure ("open more than 30 days") excludes `pending_review`. An alert whose dismissal is waiting for a second approver for 45 days is not a breach, so the one place an MLRO would look for stuck work misses exactly the four-eyes backlog.
- **SL2, CONFIRMED, low.** `alerts_closed_7d` counts an alert as closed as soon as dismissal is proposed (the disposition time is set at proposal). Throughput looks higher than the alerts actually closed.
- **SL3, CONFIRMED, medium.** The KPI function is not wired to any page or API route. The MLRO sees no breach count, average age or coverage figure anywhere I could reach. The 30-day threshold is hard-coded and not configurable. TFS and screening duties do not wait 30 days, so a single threshold is also too coarse.
- **SL4, PLAUSIBLE, low.** The alert queue shows no age column; ageing is visible only by opening each alert's panel. I checked the template source only, not a rendered column.
- **SL5, REFUTED.** Alert and status counts agree between the web queue and the mobile summary (4 open, 1 pending_review).

## Still open, most important first
- High: RK1, RK2, TH1, TH4, FZ1, NT1.
- Medium: RA1, KY1, KY2, KY4, SG1, SG2, DC1, DC2, ED3, CAL1–CAL3, PO1, CH1, FZ2, MB1, AI1, AI2, LV1, TH2, TH3, LK1, LK2, SL1, SL3.
- The long standing list from earlier reports (not re-verified today).

## BLOCKED / not checked
- A real 30-day-old alert through the normal clock (I backdated rows in the local database).
- The platform operator's console view of ageing (needs super-admin).
- goAML XSD validation, adverse media (GDELT), tesseract OCR, SMTP, HSTS, payment sign-up, rate limiting. `/system/*` and production: not touched.

## Files
`reports/daily/2026-12-27/mlro-user.md`, `mlro_user_drive.py`, `mlro-user-evidence/`.

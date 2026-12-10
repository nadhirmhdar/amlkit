# HELD: compliance calendar CAL1-CAL4, CAL6 (lead, 2026-12-10)

Status: HELD for human review. Touches route logic (`amlkit/api/routers/compliance.py`) and templates, so the routine cannot apply it.
Base: master `f3c8227121fbec1d4c3860c63b4a383a4656f975`. Repro: `repro_lead/cal_compliance_calendar_2026_12_10.py` (exit 0 = still present).

## Findings
- CAL1 `compliance.py:47`: `d["due_date"] < now` compares "YYYY-MM-DD" with an ISO timestamp, so a deadline due today is "past due" from 00:00 UTC (04:00 UAE time).
- CAL2: no code writes `completed_at` (`_DeadlineUpdate`, `compliance.py:67-71`, has no such field); `recurrence` is stored but never rolls forward.
- CAL3: `compliance_calendar.html` has no forms; no template links to `/compliance/calendar`. Create/update/delete are JSON-only.
- CAL4 `compliance.py:150`: an empty title on PATCH is treated as "no change" and returns 200; titles have no length cap.
- CAL6 (new, lead): `reminder_days_before` (`db.py:813`) is only SELECTed (`queries.py:1374,1386`); nothing sends reminders, and the API cannot set it.

## Decision needed first
Is the calendar part of the product offered to customers? If yes, do (A)+(B)+(C). If no, do (A) only and hide the page until it is finished.

## (A) CAL1 + CAL4: small, safe
```diff
-    from ...db import utcnow
-    now = utcnow()
+    from datetime import datetime, timedelta, timezone
+    today = (datetime.now(timezone.utc) + timedelta(hours=4)).date().isoformat()  # UAE (UTC+4, no DST)
     for d in deadlines:
-        d["is_overdue"] = d["due_date"] < now and d["completed_at"] is None
+        d["is_overdue"] = d["due_date"] < today and d["completed_at"] is None
```
```diff
-        body.title if body.title else None, body.due_date, body.recurrence, require_all=False)
+        body.title, body.due_date, body.recurrence, require_all=False)
```
and in `_clean_deadline_fields`: reject a title that is present but blank after strip (400), and cap title at 200 characters.

## (B) CAL2: complete + roll recurrence
New `POST /compliance/deadlines/{id}/complete` (officer/MLRO, CSRF, org-scoped): set `completed_at = utcnow()`; if recurrence is monthly/quarterly/annual(ly), insert the next occurrence (same title/description/recurrence, due date advanced with month-end clamping). Audit `compliance.deadline_completed` with `org_id`.

## (C) CAL3 + CAL6: make it usable
Add an add form, a "Mark done" button (form POST with the hidden CSRF field, matching the rest of the web app) and a user-menu link; either implement reminders (daily scheduler hook emailing MLROs `reminder_days_before` days ahead, once per deadline) or drop the column from the API/UI wording so it does not suggest reminders exist.

## Tests to add with the fix
- due today -> not overdue; due yesterday (UAE date) -> overdue.
- PATCH with `"title": ""` -> 400; 201-char title -> 400.
- complete an annual deadline -> `completed_at` set and a new row one year later; cross-org complete -> 404.

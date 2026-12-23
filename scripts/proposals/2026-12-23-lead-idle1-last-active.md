# IDLE1: `sessions.last_active` is never refreshed (lead, 2026-12-23) — HELD

Raised by the skeptic on 2026-12-23 while checking mlro-user MB6. CONFIRMED at runtime by
`repro_lead/idle1_last_active_never_refreshed_2026_12_23.py` (exit 0 on `f3c8227`).

## Defect
- `auth.create_session` sets `last_active = created_at` (`amlkit/auth.py:299-308`).
- `auth.resolve_session` rejects a session whose `last_active` is older than
  `IDLE_TIMEOUT_HOURS` = 8 (`AMLKIT_IDLE_TIMEOUT_HOURS`) (`auth.py:380-385`).
- `auth.update_session_activity` (`auth.py:395-401`) is the only writer that moves
  `last_active`, and nothing in `amlkit/`, `scripts/` or `tests/` calls it.
- Web (`api/deps.py:117`) and mobile (`api/mobile.py:104`, `:242`) both go through
  `resolve_session`, so every session ends 8 h after sign-in however active the user is.
  `SESSION_LIFETIME` (14 days, `auth.py:51`) is unreachable. `tests/test_idle_timeout.py`
  backdates `last_active` by hand and so never noticed that requests do not move it.

## Impact
Safe direction: sessions are shorter than documented, not longer. Cost: an MLRO mid-task
at hour 8 is signed out (and re-prompted for TOTP unless the trusted-device cookie
applies); POST forms submitted at that moment are lost. The code comment and the
2026-09-21 security review ("idle+absolute expiry") describe behaviour that does not exist.
Lead severity: LOW-MEDIUM (functional/documentation, not security).

## Options (needs Nadhir's decision)
A. **Make the idle timeout real** (keeps 14-day absolute cap, 8 h idle). Refresh
   `last_active` from `resolve_session`, throttled so a read does not write on every request
   (CLAUDE.md: per-request `get_db()` does no DDL; a throttled UPDATE is still a write):

```diff
--- a/amlkit/auth.py
+++ b/amlkit/auth.py
@@ def resolve_session(conn, raw_token):
     if row["last_active"]:
         idle_hours = int(os.environ.get("AMLKIT_IDLE_TIMEOUT_HOURS", IDLE_TIMEOUT_HOURS))
         idle_cutoff = now - timedelta(hours=idle_hours)
         if datetime.fromisoformat(row["last_active"]) < idle_cutoff:
             return None
+    # p14: slide the idle window, at most one write per ACTIVITY_REFRESH per session.
+    if not row["last_active"] or datetime.fromisoformat(row["last_active"]) < now - ACTIVITY_REFRESH:
+        try:
+            update_session_activity(conn, raw_token)
+        except sqlite3.OperationalError:
+            pass  # a locked DB must not sign the user out; the next request retries
     return SessionInfo(
```
   with `ACTIVITY_REFRESH = timedelta(minutes=5)` next to `IDLE_TIMEOUT_HOURS`.
   Note this also starts the idle clock for grandfathered NULL rows (intended).
   Test to add: log in, backdate `last_active` 7 h 55 m, make a request, backdate 10 min, request again -> 200.

B. **Accept an absolute 8 h lifetime as policy** (arguably defensible for sanctions/STR
   data): delete `update_session_activity`, set `SESSION_LIFETIME = timedelta(hours=8)`,
   fix the p14 comment and docs. No behaviour change.

Lead recommendation: A for web (MLROs work long sessions), and consider a shorter idle value
for mobile bearer tokens, which also answers mlro-user MB6.

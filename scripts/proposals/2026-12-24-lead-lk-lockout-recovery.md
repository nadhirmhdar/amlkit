# HELD: LK1/LK2/LK4 lockout and account recovery (lead, 2026-12-24)

Status: **HELD for Nadhir** (touches `amlkit/auth.py` and adds a route; additive-only rule forbids landing it here).
Base: master `f3c8227`. Repro: `repro_lead/lk1_lk3_anonymous_lockout_2026_12_24.py` (exit 0).

## Findings (lead verdicts)
- **LK1 LOW-MEDIUM, CONFIRMED.** 8 wrong passwords from anyone lock the account for 15 min (`auth.py:73-77`, `:576-583`), re-lockable indefinitely. Route limits (10/min per IP, 3/min per account on `/login`) slow it to ~3 min per lock but do not stop it.
- **LK2 LOW, CONFIRMED behaviour, deliberate** (`auth.py:550-556`, docstring `:508-519`). The generic message is right for wrong passwords, but it is also shown to the owner who has supplied the *correct* password; telling that person "locked" leaks nothing (they have proven knowledge of the password, same argument as the existing "verify your email" exception in `AuthError`).
- **LK3 LOW, CONFIRMED, duplicate of UL1/TK1** (`auth.py:93-99`, `:590-595`). Only when SMTP is unset. Covered by the earlier UL1 item; no new action.
- **LK4 LOW-MEDIUM, CONFIRMED.** No forgot-password flow (`login.html:122` "Contact your MLRO"; only `/profile/change-password` and MLRO-set reset `admin.py:385-401`). A one-MLRO firm that forgets its password has no in-product recovery.

## Proposed change A (LK2, small): say "locked" only after the correct password
```diff
@@ def login(...)
     failed_so_far = row["failed_login_count"]
     if row["locked_until"]:
         locked_until = datetime.fromisoformat(row["locked_until"])
         if locked_until > datetime.now(timezone.utc):
-            # Same text as an unknown email or a wrong password: nothing here
-            # confirms the account exists or when the lock lapses.
             _log_auth_event(conn, "login_failure", email, {"reason": "locked"}, ip=ip)
-            raise generic
+            # Proven password -> safe to be specific (same reasoning as the
+            # "verify your email" exception in AuthError). Wrong password or
+            # unknown email still gets the generic text.
+            if row["password_hash"] and row["is_active"] and verify_password(password, row["password_hash"]):
+                raise AuthError("This account is temporarily locked after repeated failed "
+                                "sign-in attempts. Use the unlock link emailed to you, wait "
+                                "15 minutes, or ask another MLRO to unlock it.")
+            _hasher.hash(password)  # keep timing equal to the verify path
+            raise generic
```
Test: lock the account with 8 wrong passwords; correct password -> specific text; wrong password and unknown email -> generic text.

## Proposed change B (LK1, policy): stop a stranger locking a known email
Options, pick one:
1. Count failures per (account, client IP) for the lock, and keep a much higher per-account ceiling (e.g. 50/hour) as the brute-force backstop. Needs a small `login_failures(email, ip, at)` table or reuse of `auth_log`.
2. Keep the per-account lock but make the owner immune while the unlock email is unused: the emailed link already clears it (`consume_unlock_token`, `auth.py:750`), so the gap is only when mail is down. Cheapest: no code; ensure production SMTP is configured and monitored.
Recommendation: option 2 now (confirm production SMTP), option 1 only if abuse is seen.

## Proposed change C (LK4): self-service password reset
Mirror the break-glass unlock design (`unlock_tokens`, 30 min, single use, GET shows a page only, CSRF POST redeems):
- `POST /forgot-password` (10/min per IP, always shows the same "if the address exists, we've emailed a link" text);
- `password_reset_tokens` table (additive), audit `operator.password_reset_mailed` / `operator.password_reset_self`;
- redeeming sets a new password and clears `failed_login_count`/`locked_until`, **never** the MFA lock or MFA enrolment, and revokes the operator's existing sessions.
Lost-MFA recovery for a one-MLRO firm stays out of scope (needs an identity check outside the app); document the owner/admin route in the runbook.

## Decision needed
A: yes/no. B: option 1 or 2. C: build it, or document "contact Grovisor support" as the recovery path for single-MLRO firms.

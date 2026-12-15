# HELD (2026-12-15, lead): RA1/RA2 — reactivation restores the leaver's old password

Status: **HELD for Nadhir**. Touches route logic and schema, so the routine does not change it.

## Defect (CONFIRMED at runtime on `f3c8227`)
`repro_lead/ra1_reactivation_restores_old_password_2026_12_15.py` (exit 0):
```
deactivate HTTP 303, reactivate HTTP 303, is_active=1
password_hash unchanged across deactivate/reactivate: True
forced-reset columns on operators: []
pre-deactivation session alive after reactivate: False
old password logs in after reactivate: True
audit rows: [('operator.deactivate', None), ('operator.reactivate', None)]
```
- `amlkit/api/routers/admin.py:563-591` (`admin_reactivate_operator`) only runs `UPDATE operators SET is_active=1`.
- `admin.py:523-560` (deactivate) leaves `password_hash`, trusted devices and alert assignments alone.
- Officers have no MFA, so the old password is the only factor.
- Both audit rows carry `detail=None` (RA2).

Severity (lead): **LOW-MEDIUM**. The MLRO acts deliberately and can already reset the password first (`admin.py:~385-401`). Old sessions stay revoked. MLROs still hit MFA.

## Proposed change (option A, recommended: no schema change)
On reactivate, clear the credential and mail a set-password link through the existing setup/claim token path, so the person must choose a new password:
```diff
@@ def admin_reactivate_operator(...)
-    db.execute("UPDATE operators SET is_active=1 WHERE id=? AND org_id=?", (operator_id, session.org_id))
+    db.execute("UPDATE operators SET is_active=1, password_hash=NULL, failed_login_count=0, "
+               "locked_until=NULL WHERE id=? AND org_id=?", (operator_id, session.org_id))
+    auth.revoke_trusted_devices_for(db, operator_id)
+    open_alerts = db.execute(
+        "SELECT COUNT(*) FROM alerts a JOIN operators o ON o.name = a.assigned_to "
+        "WHERE o.id=? AND a.org_id=? AND a.status IN ('open','pending_review')",
+        (operator_id, session.org_id)).fetchone()[0]
     audit(db, session.operator_name, "operator.reactivate", "operator", operator_id,
-          None, org_id=session.org_id)
+          {"password_cleared": True, "open_alerts_assigned": open_alerts}, org_id=session.org_id)
```
`auth.login` already refuses an operator with no password set ("no password set yet"), so the old password stops working at once. The reset must then be delivered through whatever set-password/claim mail the admin password-reset or setup-token flow uses. Check that `password_hash` is nullable in `db.py:SCHEMA` before adopting; if it is NOT NULL, use option B.
Also: `deactivate` should record `{"open_alerts_assigned": n}` in its audit detail (pairs with LV1).

## Option B (schema)
Add `operators.must_change_password INTEGER DEFAULT 0` (additive `_MIGRATIONS`). Reactivate sets it; login mints a session that is locked to `/account/password` until it is changed, like `mfa_lock_session`. More work, keeps the old password usable only to set a new one.

## Tests to add
- reactivate → old password login refused (option A) or session locked to password change (option B).
- reactivate audit detail is not None and includes the counts.
- deactivate → reactivate of an MLRO still requires MFA.

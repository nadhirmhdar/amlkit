"""RX1-KYT (lead 2026-12-02): a future-dated (typo'd year) cash transaction escapes
the structuring window that the same amount, correctly dated, would trip.

Two customers on a scratch DB, each gets three cash deposits of 20,000 AED
(each under the 55,000 default threshold; together 60,000 >= threshold,
count 3 >= structuring_min_count). Customer A: all three dated now.
Customer B: the third is dated 2099 (same day/month, wrong year).

Exit 0 = defect reproduces (A's third deposit raises `structuring`, B's does not).
Exit 1 = fixed (B's 2099 deposit rejected, or B also raises structuring).
Local only: function level, no network, no HTTP, no /system/* call.
"""
import os, sys, tempfile
from datetime import datetime, timedelta, timezone
from amlkit import db
from amlkit.cases.manager import record_transaction
from amlkit.screening.kyt import get_rule_config

conn = db.connect(os.path.join(tempfile.mkdtemp(), "t.db"))
with conn:
    oid = conn.execute("INSERT INTO organizations (name, slug, created_at) VALUES ('O','o','2026-12-02')").lastrowid
    ids = []
    for ref in ("C-A", "C-B"):
        ids.append(conn.execute(
            "INSERT INTO customers (org_id, reference, full_name, canonical_key, customer_type, status,"
            " retention_until, onboarded_at, created_at, updated_at)"
            " VALUES (?, ?, 'Test Person '||?, 'test person '||?, 'individual','active','2036-12-02',"
            " '2026-12-02','2026-12-02','2026-12-02')", (oid, ref, ref, ref)).lastrowid)
cfg = get_rule_config(conn, oid)
print("threshold", cfg["large_cash_threshold_aed"], "window_days", cfg["structuring_window_days"],
      "min_count", cfg["structuring_min_count"])
amt = 20000.0
assert amt < cfg["large_cash_threshold_aed"] <= 3 * amt and cfg["structuring_min_count"] <= 3
now = datetime.now(timezone.utc).replace(microsecond=0)
dates = [now - timedelta(hours=2), now - timedelta(hours=1), now]
results = {}
for label, cid, third in (("A_correct", ids[0], dates[2]), ("B_2099", ids[1], dates[2].replace(year=2099))):
    rules = []
    for ts in (dates[0], dates[1], third):
        try:
            _, trig = record_transaction(conn, cid, oid, direction="in", method="cash", amount=amt,
                                         occurred_at=ts.isoformat())
        except ValueError as e:
            print(label, "rejected:", e); sys.exit(1)
        rules.append(sorted({getattr(t, "rule_key", None) or (t.get("rule_key") if isinstance(t, dict) else str(t)) for t in trig}))
    results[label] = rules
    print(label, "third occurred_at:", third.isoformat(), "rules per txn:", rules)
a_hit = "structuring" in results["A_correct"][2]
b_hit = "structuring" in results["B_2099"][2]
print(f"structuring on A (correct date)={a_hit}  on B (2099 typo)={b_hit}")
sys.exit(0 if a_hit and not b_hit else 1)

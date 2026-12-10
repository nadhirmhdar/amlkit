"""Lead repro (2026-12-10): compliance calendar CAL1/CAL2/CAL6.

Static read of the checked-out tree, no app import needed. Exits 0 when the
defects reproduce, 1 when they are fixed.
  CAL1: the overdue test compares a date string with a timestamp string.
  CAL2: nothing writes completed_at; the update model has no completed_at field.
  CAL6: reminder_days_before is never read by any sender (only SELECTed).
"""
import pathlib
import re
import sys

root = pathlib.Path(__file__).resolve().parents[1]
src = (root / "amlkit/api/routers/compliance.py").read_text()

cal1_line = 'd["is_overdue"] = d["due_date"] < now' in src
# Behaviour of that comparison for a deadline due today (utcnow() is an ISO timestamp):
cal1_due_today_overdue = "2026-12-10" < "2026-12-10T01:40:00+00:00"

update_model = re.search(r"class _DeadlineUpdate\(BaseModel\):(.*?)\n\n", src, re.S).group(1)
writers = [p for p in (root / "amlkit").rglob("*.py")
           if re.search(r"completed_at\s*=\s*\?|SET[^\"']*completed_at", p.read_text())
           and "compliance" in p.read_text()]
cal2 = "completed_at" not in update_model and not writers

readers = [str(p.relative_to(root)) for p in (root / "amlkit").rglob("*.py")
           if "reminder_days_before" in p.read_text()]
cal6 = set(readers) <= {"amlkit/db.py", "amlkit/queries.py"}

print(f"cal1_string_compare_present={cal1_line}")
print(f"cal1_due_today_flagged_overdue={cal1_due_today_overdue}")
print(f"cal2_no_completed_at_write={cal2} writers={writers}")
print(f"cal6_reminder_only_in={sorted(readers)} unused={cal6}")
ok = cal1_line and cal1_due_today_overdue and cal2 and cal6
print(f"CAL_reproduced={ok}")
sys.exit(0 if ok else 1)

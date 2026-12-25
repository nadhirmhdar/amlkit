"""FB2 repro (lead, 2026-12-25): amlkit.pii._PASSPORT masks the wrong token.

Exits 0 when the defect reproduces on the checked-out tree:
  * "passport number is X1234567" keeps the real number and masks "number";
  * "passport expired yesterday" masks the ordinary word "expired" (false positive,
    affects every log record via logging_config).
Run from a master worktree: PYTHONPATH=. python repro_lead/fb2_passport_redaction_2026_12_25.py
"""
import sys

from amlkit.pii import redact

cases = {
    "missed_number": "passport number is X1234567",
    "false_positive_word": "passport expired yesterday",
    "quoted": "passport 'X1234567'",
}
out = {k: redact(v) for k, v in cases.items()}
for k, v in out.items():
    print(f"{k}: {cases[k]!r} -> {v!r}")

missed = "X1234567" in out["missed_number"]
false_pos = "expired" not in out["false_positive_word"]
quoted_missed = "X1234567" in out["quoted"]
print(f"FB2_missed={missed} FB2_false_positive={false_pos} FB1_quoted_missed={quoted_missed}")
sys.exit(0 if (missed and false_pos) else 1)

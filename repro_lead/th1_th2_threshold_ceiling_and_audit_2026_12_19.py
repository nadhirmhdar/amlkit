"""TH1/TH2 (lead L-227/L-228, 2026-12-19): the org alert threshold may be set to 1.0,
which drops a one-middle-name-missing variant; and the reset-to-default path writes no
audit row (set path audits only the new value).

TH1 is scorer-level (no DB, no server). TH2 is a source check of both route handlers
(web admin.py + mobile.py): the `None`/blank branch returns before any audit() call, and
the set branch's audit detail carries no previous value.
Run from the repo root: python repro_lead/th1_th2_threshold_ceiling_and_audit_2026_12_19.py
Exit 0 = both defects reproduce; exit 1 = fixed (either one).
"""
import inspect
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from amlkit import queries  # noqa: E402
from amlkit.match.scorer import DEFAULT_THRESHOLD, score_entity  # noqa: E402
from amlkit.api import mobile  # noqa: E402
from amlkit.api.routers import admin  # noqa: E402

QUERY, LISTED = "Mohammed Ali Al-Rashid", "Mohammed Ali Hassan Al-Rashid"
r = score_entity(QUERY, [LISTED])
hit_default = r.score >= DEFAULT_THRESHOLD
max_allowed = 1.0  # both routes: MIN_ALERT_THRESHOLD <= x <= 1.0
hit_at_max = r.score >= max_allowed
print(f"score={r.score:.3f} default={DEFAULT_THRESHOLD} hit_at_default={hit_default} "
      f"min_allowed={queries.MIN_ALERT_THRESHOLD} hit_at_1.0={hit_at_max}")
th1 = hit_default and not hit_at_max


def reset_branch_audits(src: str, marker: str) -> bool:
    i = src.index(marker)
    j = src.index("return", i)
    return "audit(" in src[i:j]


web = inspect.getsource(admin.admin_set_threshold)
mob = inspect.getsource(mobile.api_admin_set_threshold)
web_reset_audited = reset_branch_audits(web, "if not raw:")
mob_reset_audited = reset_branch_audits(mob, "if body.threshold is None:")
prev_in_detail = any(k in web + mob for k in ("previous", "old_threshold", "from_threshold"))
print(f"web_reset_audited={web_reset_audited} mobile_reset_audited={mob_reset_audited} "
      f"previous_value_in_audit_detail={prev_in_detail}")
th2 = not web_reset_audited and not mob_reset_audited and not prev_in_detail
print(f"TH1_reproduced={th1} TH2_reproduced={th2}")
sys.exit(0 if (th1 and th2) else 1)

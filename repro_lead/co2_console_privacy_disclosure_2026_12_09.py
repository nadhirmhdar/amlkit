"""CO2 (2026-12-09): super-admin drill-downs into a firm's alerts/customers are
audited, but the public privacy page never says vendor staff can open firm data,
and the /console overview itself writes no audit row.

Static check on the checked-out tree (no app start, no network). Exit 0 when the
gap reproduces, 1 otherwise.
"""
import re
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
console = (root / "amlkit/api/routers/console.py").read_text()
privacy = (root / "amlkit/web/templates/privacy.html").read_text().lower()

drill_audited = ('"console.org_alerts.view"' in console
                 and '"console.org_customers.view"' in console)
overview = console.split("def console_view", 1)[1].split("@router", 1)[0]
overview_audited = "audit(" in overview
words = r"support staff|vendor|super.?admin|grovisor staff|our staff|access (to )?your (firm'?s )?data|personnel|employees"
privacy_mentions = bool(re.search(words, privacy))

print(f"drilldowns_audited={drill_audited}")
print(f"overview_audited={overview_audited}")
print(f"privacy_mentions_vendor_access={privacy_mentions}")
reproduced = drill_audited and not privacy_mentions
print(f"CO2_reproduced={reproduced}")
sys.exit(0 if reproduced else 1)

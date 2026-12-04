"""CH1 repro: docs/CHANGELOG.md (served at /changelog) predates user-visible screening merges.

Exit 0 = defect present: at least one commit on the given ref that touches
amlkit/match/ or amlkit/screening/ is newer than the newest changelog heading.
Exit 1 = changelog is current. Read-only: git and file reads only.
Usage: python repro_lead/ch1_changelog_stale_vs_screening_merges_2026_12_04.py [ref]
"""
import datetime as dt
import re
import subprocess
import sys

ref = sys.argv[1] if len(sys.argv) > 1 else "origin/master"
text = subprocess.run(["git", "show", f"{ref}:docs/CHANGELOG.md"], capture_output=True,
                      text=True, check=True).stdout
dates = [dt.datetime.strptime(m, "%d %B %Y").date()
         for m in re.findall(r"^## (\d{1,2} [A-Z][a-z]+ \d{4})\s*$", text, re.M)]
newest = max(dates)
log = subprocess.run(["git", "log", "--format=%h %ad %s", "--date=short",
                      f"--since={newest + dt.timedelta(days=1)}", ref, "--",
                      "amlkit/match/", "amlkit/screening/"],
                     capture_output=True, text=True, check=True).stdout.strip().splitlines()
print(f"ref={ref} newest_changelog_entry={newest} headings={len(dates)}")
print(f"screening_commits_after_entry={len(log)}")
for line in log:
    print("  " + line)
sys.exit(0 if log else 1)

# QA regression, 2026-12-21: GREEN (no change)

Instructions I ran under: standing qa-regression job; local test data only, no production access, no `/system/*` calls, no secrets, additive-only, never push to master; stop after reporting.

`origin/master` is `f3c8227121fbec1d4c3860c63b4a383a4656f975`, the SHA of my last full run (2026-11-24: 3023 passed, 2 skipped, 0 failed; ID and list sweeps found 0 cross-tenant leaks). No PR has been opened or merged since: the newest is #468 (merged 2026-11-23), then #467 and #466. Under the no-change shortcut I did not re-run the suite or sweeps. Findings: none. Not checked: the same list as 2026-11-24 (`/system/grant-trial` live call, trial-end enforcement with billing on, adversarial PEP de-dup/DOB tests, sign-up/Stripe webhook paths, `--no-cpu-throttling` effect, OCR, `GOOGLE_CLOUD_PROJECT` paths). Note: run the suite with `PATH=/usr/local/bin:/usr/bin:/bin` because of the harness `rm-guard`.

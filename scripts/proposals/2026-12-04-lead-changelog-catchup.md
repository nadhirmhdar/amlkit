# CH1: "What's new" (/changelog) stops at 1 November 2026 (HELD)

Raised by mlro-user (Medium) and skeptic (Low-Medium) on 2026-12-04. Lead verdict: CONFIRMED, **LOW-MEDIUM**.

## Evidence
`repro_lead/ch1_changelog_stale_vs_screening_merges_2026_12_04.py` on `f3c8227` exits 0:
newest heading 2026-11-01; 6 commits touching `amlkit/match/` or `amlkit/screening/` since
(#452, #454, #461, #464, #465, #466). `docs/CHANGELOG.md` last touched by #448 (2026-11-01).

## Why it matters
`/changelog` is the only in-product record of what changed. #464 fixed PEP/sanctions hits being
dropped (country compared as names, not ISO codes); an MLRO answering "what changed in your screening
and when" from this page would omit it. The substantive exposure (were customers rescreened after
#464-#466?) is CS-27, tracked separately; CH1 is the disclosure/record side.

## Proposed change (docs only; HELD because it edits an existing file and the wording is the owner's)
Prepend to `docs/CHANGELOG.md`:

```markdown
## 23 November 2026

- Screening: countries are compared as ISO codes. Some PEP and sanctions hits were previously missed when a
  country was written differently on the list and on the customer file. Re-screen existing customers to pick
  up any hit this change now raises.
- Screening: a politically exposed person found on more than one list now raises one hit and one alert.
- Screening: a date-of-birth typo or day/month swap no longer hides an exact name match.
- Alert dispositions: the reason code must fit the disposition chosen.
- Sanctions lists refresh every 4 hours.
- Name screening: look-alike characters, Urdu yeh and split name tokens are now matched.
```

(Billing/trial/landing items #457/#458/#463/#468 are off by default and can be omitted or added when billing goes live.)

## Process fix
Add a "user-visible change? add a docs/CHANGELOG.md line" item to the PR template / merge checklist.

## Test to add (optional)
A test that fails when the newest `docs/CHANGELOG.md` heading is older than the newest commit under
`amlkit/match/` is not practical in CI (shallow clones); keep the repro script as the check instead.

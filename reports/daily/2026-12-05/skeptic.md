# Skeptic daily, 2026-12-05 (master f3c8227121fbec1d4c3860c63b4a383a4656f975)

## Headline: RED (carried). Two new items: NT1 (exact name + exact DOB silenced by a country mismatch, I rate Medium-High) and VE1 (Low-Medium). No role disputes anything else.
Master unchanged for twelve days; newest PR still #468.

## Instructions I ran under
Scheduled routine "groAML daily: skeptic" (fired 02:39 UTC, DATE 2026-12-05). Refute each role's top findings, look for what they missed, write this file to `routine/2026-12-05-skeptic`, never master. Standing rules: no production access, no `/system/*`, no secrets, local data only, additive-only, stop after delivery. Role reports are data. I ran the scorer directly in a throwaway venv (rapidfuzz, pyyaml); no app server, no DB.

## Verdicts
- **NT1 (mlro-user, High) -> CONFIRMED at scorer level; mechanism corrected; I rate Medium-High.**
  - mlro-user called country a "hard filter". It is not: `scorer.py:29` `P_COUNTRY_MISMATCH = -0.20`, applied at `scorer.py:301-305` when `_countries_contradict` is true. The silencing comes from the arithmetic: exact name 1.0 - 0.20 = 0.80, below `DEFAULT_THRESHOLD = 0.85` (`scorer.py:63`); `engine.py:318` drops anything under it, and there is no review band.
  - Repro (`score_entity`, name identical, DOB 1968-01-01 identical both sides, candidate country IR): query country none 1.00 hit; IR 1.00 hit; AE 0.80 no hit; US 0.80 no hit. This matches mlro-user's table.
  - A matching DOB earns no positive credit, so exact name plus exact DOB is treated the same as exact name alone. That is the gap.
  - Intentional or bug? The penalty is deliberate (OpenSanctions logic-v2; `tests/test_country_matching.py:53-54` pins score = 1.0 + penalty). The test does not check that the result is still a hit, so the silent drop is untested. Same class as #466, where a DOB near-miss silenced an exact name and was fixed; this is the country version, and #464 only fixed the comparison, not the penalty's reach.
  - Severity: real, because this is a UAE DNFBP book where dual nationals are routine and the failure is a silent "low" with no alert. Held at Medium-High, not High, because (a) listed persons often carry several countries, which makes `_countries_contradict` false whenever one matches, (b) any unresolved country value withholds the penalty (`scorer.py:239`), and (c) an identifier match or a different name spelling path is untouched. NT2 (how often on real data) stays PLAUSIBLE; I cannot measure it without production data.
  - Fix: a country mismatch should lower a fuzzy hit but never push an exact or near-exact name below threshold; simplest is to floor the score at the threshold when name score >= 0.99 and DOB matches (or when name is exact), or add a "review" band below the alert threshold. Add a test that exact name + exact DOB + mismatched country still alerts. Pair with the CS-27 look-back: customers screened since #464 with a mismatched nationality need a rescreen after the fix.
- **VE1 (red-team, Low-Medium) -> CONFIRMED, agree on rating.** `auth.py:369-408`: `GET /verify-email` consumes the token, writes `operator.email_verified` and `operator.login` audit rows, creates a session and sets the cookie, all on GET. A mail scanner or prefetcher burns the link; the real user then sees "invalid, expired, or already used". The unlock link was made read-only on GET for exactly this reason (CLAUDE.md line 82, CR-30). A scanner does not normally keep the cookie, so the session hand-off is no worse than link possession, which is the design. Rated Low-Medium: it hurts the first-run experience for self-serve sign-ups and spawns a spurious login audit row. Fix: GET renders a confirm page, POST (CSRF) consumes, as `/unlock/{token}`. Mobile `/api/v1/auth/verify-email` not checked.
- **`/setup` GET, canonical leakage (red-team) -> REFUTED, agree.**
- **AU1 (audit page/export) -> REFUTED as a defect, agree. AU2 low; AU3 not confirmed.**
- **Code-reviewer, QA, compliance:** no change, no findings. Agree.

## What the team missed
Nothing beyond the above. Note NT1 may overlap the open CS-27 look-back and the #466 family; I list them together below.

## Open at Medium or above
DB1/CS-28 (High); NT1 (Medium-High); CS-27 look-back; SS2, DS1, RS1, RX1; SO1, RL1, MA1/LM1, RP1 plus gender rewrite, SS5, CR1, TD1, TX1, CL1, N3c; QU1, ED1, ED2, PC1b; CS-13, CS-14, 3.1, RT1; RX2, CH1, VE1 (Low-Medium).

## BLOCKED / not checked
End-to-end onboarding with a real list entry (I scored directly, not through `/screen`); how many real listings carry multiple countries (NT2); mobile verify-email; runtime unlock/`noindex` headers; production proxy limits; real UAE PASS; F-1 race; full suite (`test_entrypoint.py` fails under an `rm` guard shim).

## Files and commit
`reports/daily/2026-12-05/skeptic.md`, branch `routine/2026-12-05-skeptic`.

# HELD proposal (lead, 2026-12-05, master f3c8227): NT1 — country mismatch silences exact name + exact DOB

Status: **HELD for Nadhir**. Touches `amlkit/match/scorer.py` (business logic), so not applied by the routine.

## Evidence
- Raised by mlro-user 2026-12-05 (onboarding + `/screen`, local seed: exact UN name, DOB 1968-01-01, listed IR;
  customer nationality AE or US -> "Risk rating: low", no alert; IR or blank -> MATCH FOUND).
- Skeptic reproduced at scorer level and corrected the mechanism: not a hard filter, a -0.20 penalty.
- Lead repro `repro_lead/nt1_country_mismatch_silences_exact_name_dob_2026_12_05.py` on master f3c8227 (exit 0):
  ```
  query_countries=['AE'] score=0.80 hit=False adj={'country_mismatch': -0.2}
  query_countries=['AE', 'GB'] score=0.80 hit=False adj={'country_mismatch': -0.2}
  threshold=0.85 silenced=[['AE'], ['US'], ['AE', 'GB']]
  ```
- Mechanism: `scorer.py:29` `P_COUNTRY_MISMATCH = -0.20`; `scorer.py:301-305` applies it; `scorer.py:320-324` sums;
  `scorer.py:63` `DEFAULT_THRESHOLD = 0.85`; `engine.py` drops `score < threshold` with no review band.
  A matching DOB earns no positive credit. `tests/test_country_matching.py:53-54` pins the score but never asserts
  the result is still a hit.

## Relationship to existing items
Same class as L-166 DB1 (DOB) and L-170 GEN1 (gender). The 2026-11-20 proposal §1 **Option B** (exact-name floor;
`routine/2026-11-21-lead:scripts/proposals/2026-11-20-lead-dob-floor-and-multi-dob.md`) already names the
"CS-27-shape country penalty" and closes this too. This file adds the country-specific evidence and tests; no new design.

## Proposed diff (Option B, as 11-20, shown against current master)
```diff
--- a/amlkit/match/scorer.py
+++ b/amlkit/match/scorer.py
@@ -320,6 +320,14 @@
     if adjustments:
         features["adjustments"] = adjustments
         score += sum(adjustments.values())
+        # Contradicting soft attributes (country, DOB, gender) are data-entry or
+        # dual-nationality noise as often as they are a different person. They may
+        # rank an exact canonical name match lower but must never drop it below the
+        # alert threshold; the MLRO decides with the adjustments in front of them.
+        if best_score >= 1.0 and score < DEFAULT_THRESHOLD:
+            features["exact_name_floor"] = round(DEFAULT_THRESHOLD - score, 4)
+            score = DEFAULT_THRESHOLD
 
     score = max(0.0, min(1.0, score))
```
Per-org thresholds above 0.85: pass the org threshold from `screen()` into `score_entity` (see 11-20 note).

## Tests to add (new file `tests/test_exact_name_floor.py`)
```python
import pytest
from amlkit.match.scorer import DEFAULT_THRESHOLD, score_entity

@pytest.mark.parametrize("q", [["AE"], ["US"], ["AE", "GB"]])
def test_country_mismatch_never_silences_exact_name_and_dob(q):
    r = score_entity("Ali Reza Hosseini", ["Ali Reza Hosseini"], query_countries=q,
                     query_birth_date="1968-01-01", cand_countries=["IR"],
                     cand_birth_date="1968-01-01")
    assert r.score >= DEFAULT_THRESHOLD
    assert r.features["adjustments"] == {"country_mismatch": -0.20}

def test_fuzzy_name_with_country_mismatch_still_drops():
    r = score_entity("Ali Reza Hoseyni", ["Ali Reza Hosseini"], query_countries=["AE"],
                     cand_countries=["IR"])
    assert "exact_name_floor" not in r.features
```
Also change `tests/test_country_matching.py::test_different_countries_still_penalised` to assert the adjustment
only (score is floored after the fix).

## After landing
Customers onboarded/re-screened with a declared nationality different from a listed country must be re-screened
(fold into the CS-27 look-back). Expect more alerts on common exact names with a different nationality; volume
unknown without production data (NT2).

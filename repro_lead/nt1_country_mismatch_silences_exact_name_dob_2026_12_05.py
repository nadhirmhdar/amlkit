"""NT1 (lead L-188, 2026-12-05): a country mismatch silences an exact name + exact DOB hit.

Scorer-level only (no DB, no server). Needs rapidfuzz + pyyaml.
Run from the repo root: python repro_lead/nt1_country_mismatch_silences_exact_name_dob_2026_12_05.py
Exit 0 = defect reproduces (exact name + identical DOB + mismatched country scores below
DEFAULT_THRESHOLD); exit 1 = fixed.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from amlkit.match.scorer import DEFAULT_THRESHOLD, score_entity  # noqa: E402

NAME, DOB, LISTED = "Ali Reza Hosseini", "1968-01-01", ["IR"]
silenced = []
for q in (None, ["IR"], ["AE"], ["US"], ["AE", "GB"]):
    r = score_entity(NAME, [NAME], query_countries=q, query_birth_date=DOB,
                     cand_countries=LISTED, cand_birth_date=DOB)
    hit = r.score >= DEFAULT_THRESHOLD
    print(f"query_countries={q} score={r.score:.2f} hit={hit} "
          f"adj={r.features.get('adjustments', {})}")
    if q and not hit:
        silenced.append(q)
print(f"threshold={DEFAULT_THRESHOLD} silenced={silenced}")
sys.exit(0 if silenced else 1)

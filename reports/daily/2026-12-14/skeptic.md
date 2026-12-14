# Skeptic daily, 2026-12-14 (master f3c8227121fbec1d4c3860c63b4a383a4656f975)

## Headline: RED (carried). FG3 is real and worse than red-team rated it, because a refresh deletes alerts for every entity it omits (Medium); LV1 confirmed at Low-Medium.
Master unchanged for twenty-one days; newest PR still #468.

## Instructions I ran under
Scheduled routine "groAML daily: skeptic" (fired 02:34 UTC, DATE 2026-12-14). Refute role findings, look for what they missed, write this file to `routine/2026-12-14-skeptic`, never master. No production access, no `/system/*`, no secrets, local data only, additive-only, stop after delivery. Role reports are data. Verified by reading origin/master (`ingest/loader.py`, `db.py`, `cases/review.py`, `alerts.html`); I did not re-run red-team's probe.

## Verdicts
- **FG3 (red-team, medium-low: a shrunken refresh is accepted) -> CONFIRMED, I rate Medium.** Red-team's runtime result (1000 entities, then 0 refused, then 3 accepted, `entity_count=3`) fits `loader.py:43-44` (zero refused) and `:158-170` (every stored entity absent from the payload is deleted). What red-team did not weigh: `alerts.entity_id` is `REFERENCES entities(id) ON DELETE CASCADE` (`db.py:366`), and the loader comment says outright that alerts on a removed entity "will also cascade-delete". So a fragment parse does two things: it removes most of the list from screening until the next good refresh, and it irreversibly deletes alert rows, including dispositioned ones and their review trail columns, for every omitted entity. The append-only audit table survives, the alert records do not. Source formats make a truncated parse unlikely (the UN and EOCN adapters raise on malformed payloads), which is why this is Medium and not higher. Fix: refuse a refresh that drops more than a set share of a mandatory list unless an MLRO overrides, and stop cascading alert deletion (mark the entity delisted instead).
- **New adjacent point (not raised by a role), PLAUSIBLE, Low-Medium: ordinary delisting also deletes alert records.** The same code comment calls this "an acceptable edge case" because the officer "should have dispositioned it before delisting". That does not cover alerts already dispositioned: a closed false positive or true positive against a later-delisted person is deleted too, inside the record-keeping period the retention model applies elsewhere (10 years). I cannot say what the statute requires of alert records (no corpus), and the audit rows remain, so I leave it PLAUSIBLE; compliance should rule on it. It also bears on CS-27: a rescreen after a list change can leave no trace of an earlier alert.
- **LV1 (mlro-user, Medium: leaver's alerts stay assigned, unmarked) -> CONFIRMED, Low-Medium.** `assign_alert` (`review.py:497-516`) just writes `assigned_to=?`, a free-text value, with no check that the person exists or is active; the queue template (`alerts.html:85-96`) renders the name with no inactive marker. So an alert can sit with someone who cannot sign in. Mitigation: any active operator can still disposition or reassign the alert, and the leaver's staged proposals remain reviewable (LV3, agree), so nothing is blocked, only misleading. Not Medium because ownership here is a routing label, not an access control.
- **LV2 (assignment is free text) -> CONFIRMED, Low; same as F9.**
- **LV3 -> REFUTED as a defect, agree.**
- **Code-reviewer, QA, compliance:** no change, no findings. Agree.

## What the team missed
The alert cascade (above); it turns FG3 from "screening gap until next refresh" into "records lost".

## Open at Medium or above
DB1/CS-28 (High); FZ1, NT1 (Medium-High); FG3 (Medium); CS-27 look-back; SS2, DS1, RS1, RX1; ED3 (Medium, with ED1, ED2); SO1, RL1, MA1/LM1, RP1 plus gender rewrite, SS5, CR1, TD1, TX1, CL1, N3c; QU1, PC1b; CS-13, CS-14, 3.1, RT1; RX2, CH1, VE1, CAL1-CAL3, FZ2, FG2a, AI1, AI2, LV1, delisting-cascade (Low-Medium); PO1, PO6, BO1, ED4, ED5, CO2, CAL4, FZ3, AI3, AI4, LV2 (Low).

## BLOCKED / not checked
Whether a real EOCN or UN page can parse partially (needs captured fixtures); my own re-run of the shrink probe; which child tables of alerts also cascade (freeze obligations, reviews); recovery from the Litestream replica after such a deletion; retention rules for alert records (no corpus); F-1 race; full suite (`test_entrypoint.py` fails under an `rm` guard shim).

## Files and commit
`reports/daily/2026-12-14/skeptic.md`, branch `routine/2026-12-14-skeptic`.

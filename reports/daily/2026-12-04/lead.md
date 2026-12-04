# Lead consolidated report: 2026-12-04

## 1. Headline: AMBER. Master unchanged for the eleventh day; one new item, CH1 (LOW-MEDIUM, CONFIRMED): the in-product "What's new" page stops at 1 Nov 2026 and omits the #464 dropped-hit fix.
Master `f3c8227121fbec1d4c3860c63b4a383a4656f975` (`git ls-remote`, today), same since 11-24. Newest PR #468 (merged 11-23); only draft #411 (docs) updated (per QA/compliance `gh api`). All six role branches present on first fetch. Run date 2026-12-04 UTC. Not a "no change" run: mlro-user raised CH1.

## 2. Per role
| Role | Job | One-line result | Evidence quality | My confidence |
|---|---|---|---|---|
| code-reviewer | done (no-change shortcut) | GREEN; CR-52/53/54 carried | `ls-remote` | High |
| qa-regression | done (no-change shortcut) | GREEN; 11-24 full run (3023/2/0) still applies | `ls-remote`, `git log`, `gh api` | High |
| red-team | done (source read only, venv lost) | Unlock page indexable (dup of UL1); Referer leak REFUTED | file reads, no command output | Medium (UL1 already reproduced by me 12-03) |
| compliance-specialist | done (no-change shortcut) | AMBER unchanged; CS-27 still unconfirmed | `ls-remote`, `gh api` | High |
| mlro-user | done | CH1 changelog stale (Medium); CH2 dot logic REFUTED; CH3 rescreen advice PLAUSIBLE | driver + JSON log + page dump | High |
| skeptic | done | CH1 CONFIRMED at Low-Medium; CH3 = CS-27; UL1 duplicate | git/file reads | High |

## 3. Consolidated findings
| id | Sev (lead) | Raised by | Skeptic | Lead verdict | Action |
|---|---|---|---|---|---|
| **L-187 CH1** `docs/CHANGELOG.md` (`/changelog`) newest entry 2026-11-01; 17 commits since, 6 in `amlkit/match`/`screening` incl. #464/#465/#466 | **LOW-MEDIUM (new)** | mlro-user (Medium), skeptic (Low-Med) | Low-Medium | **CONFIRMED**: `ch1_` exit 0 (`newest_changelog_entry=2026-11-01 screening_commits_after_entry=6`) | HELD `scripts/proposals/2026-12-04-lead-changelog-catchup.md` (draft entries + checklist line) |
| CH2 unseen-dot logic | none | mlro-user | REFUTED | REFUTED (role log) | Closed |
| CH3 no rescreen advice after #464-#466 | (part of CS-27) | mlro-user | = CS-27 | duplicate of L-163 CS-27 | Folded into CS-27; draft CH1 entry tells users to re-screen |
| UL1 unlock page indexable (red-team today) | LOW | red-team, skeptic | Low (dup) | duplicate of L-186, CONFIRMED 12-03 | HELD 12-03 proposal |
| Referer leakage from unlock page | none | red-team | REFUTED | REFUTED (role reading; `strict-origin-when-cross-origin`) — not re-run | Closed |
| L-183/L-185 RX1, RX1-KYT | MEDIUM | mlro-user, skeptic, lead | Medium | CONFIRMED 12-03; master unchanged | HELD 12-01 + 12-02 |
| L-166 DB1/CS-28/CR-48 | MEDIUM-HIGH | 5 roles | High | CONFIRMED 11-24 | HELD; **Nadhir** |
| L-163 CS-27 look-back | HIGH (operational) | compliance, skeptic, mlro-user (CH3) | carried | unconfirmed | **Nadhir** |
| L-184 RX2/RX4/RX8, L-182 RT4, L-181 RS1, L-180 DS1, L-178 ST-1=SS2, L-176 F-1, L-177 F-2 and the older carried set (L-179, PC1/PC1b, L-174/175, L-172/171, L-170, L-168, L-167, CS-30, L-164, L-162, L-159, L-161, L-156, L-173, L-169, CR-52/53/54, CS-31, SL2, CR-50/51, HP2, RX6) | as 12-03 | | | unchanged (master unchanged) | HELD / carried |

**Adjudication:** CH1 at LOW-MEDIUM, siding with the skeptic over mlro-user's Medium: the page is a product notice, not a control, and the real exposure (unrescreened customers) is already High under CS-27. It ranks above UL1 because it bears on what a firm tells a regulator. Red-team's unlock finding is the same defect as UL1; one item. No FIXED-on-master items (no commits since 11-24).

## 4. Combined assessment
1. No application change for eleven days; suite green on this SHA (QA 3023/2/0, 11-24).
2. CH1 and CS-27 are one story: the #464-#466 screening fixes shipped with no user-facing record and no confirmed rescreen.
3. All held defects remain live (master unchanged since the 12-03 lead run where all nine repros exited 0).
4. Roles are now mostly finding Low items or duplicates; value is in landing held fixes.
5. CS-27, DB1 and RX1 remain the priorities; CH1 is a cheap docs-only fix that should ride with the CS-27 follow-up.

## 5. Corrections I made
Branch `routine/2026-12-04-lead` built on `routine/2026-12-03-lead`; new files only, no `/system/*`, no network beyond git. New container: no venv rebuilt, so the nine earlier `repro_lead/` scripts were **not re-run today** (master SHA identical to 12-03, when all exited 0).
- Owed from 12-03: none.
- New `repro_lead/ch1_changelog_stale_vs_screening_merges_2026_12_04.py` (git reads only; exit 0 = defect present).
- New HELD `scripts/proposals/2026-12-04-lead-changelog-catchup.md`: evidence, draft changelog entries, checklist item.
- New evidence `reports/daily/2026-12-04/evidence/lead_checks_2026_12_04_on_f3c8227.txt`:
  ```
  ref=origin/master newest_changelog_entry=2026-11-01 headings=2
  screening_commits_after_entry=6
    bfb0253 2026-11-19 ... (#466)   a524fba 2026-11-19 ... (#465)   cdf3801 2026-11-18 ... (#464)
    bbc035d 2026-11-07 ... (#461)   39d1303 2026-11-02 ... (#452)   f368e4c 2026-11-02 ... (#454)
  exit=0
  ```
- Commit SHA: in the final reply.

## 6. Decisions needed from Nadhir
1. **CS-27 look-back (urgent, carried):** confirm a refresh + `rescreen_all` ran after 2026-11-18 14:36 UTC, review its alerts, record the window (from at least 2026-10-04).
2. **CH1 (new):** approve/adjust the draft changelog entries (especially the "re-screen existing customers" line, which depends on your CS-27 answer) and the merge-checklist line.
3. **Exact-name floor (L-166 + L-170):** Option B recommended, with DB2.
4. **RX1/RX1-KYT/RX2:** approve rejecting `occurred_at` > today + 1 day and a warning for closed customers.
5. UL1, staleness bundle, F-1/F-2, RT4: as 12-03.

## 7. Next run: carried over
- Owed by the lead: none. If master moves, rebuild the venv and re-run all ten `repro_lead/` scripts (ch1_ needs only git).
- Still untested: `purge_expired` dry run on seeded expired data; `/admin/rescreen` over HTTP on stale vs fresh lists; F-1 with two real writers; whether CI runs `tests/test_entrypoint.py`; DS1 over HTTP; RX2-KYT; UAE PASS with a real proxy chain; production proxy/uvicorn URL-size limits; other token-in-path pages (email verify, setup links) for noindex.
- Landing order: (1) CS-27 follow-ups + CH1 entries with L-166/L-170 + DB2; (2) RX1 bound; (3) L-168 + CR-49; (4) delisting set with F-1; (5) L-169; (6) staleness bundle; (7) F-2, EV1+EV4, CR-52, RT4, RX2/RX4/RX8, UL1 and the rest.

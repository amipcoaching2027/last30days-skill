---
title: Current repair state
date: 2026-12-08
updated: 2026-12-09
status: failed-finite-evaluation-reverted
last_verified_source: 8378d231795485a9e9f74bbc3586440e2c3cf159
---

# Current repair state

## Latest bounded support/call repair

The latest [bounded support/call repair](20261209_support-repair.md) completed one candidate and all **20** current-comparison outcomes. Candidate facts were **14/15, 14/15, 11/15** versus original **10/15, 9/15, 9/15**; support was **110/113** versus **131/131**. Candidate semantic callbacks were **12 / 12 / 10**, follow-up cases **3 / 3 / 2**, mean controller time **230.0s** versus **79.9s**, and fresh recovery **2/5** for both. The target remains **unmet**. Candidate `bb7a5d0` was rejected and reverted in `8378d23`, exactly restoring starting source before documentation. Restored code passed **14,157 tests, 88.70% coverage**. See the [full result](../research-support-repair-results.md). Publication and package status are verified separately in `outputs/SUPPORT-REPAIR-PUBLICATION.json`; this pointer is not itself a build claim.

## Preceding query-repair developer phase

The prior authorized query repair is complete as a bounded developer investigation, with the project target **unmet**. [The current record](20261209_query-repair.md) preserves both three-case pilots: 15/15 facts each; 53/54 support, 10 calls, 601,665.955ms for query preservation; 59/59 support, 12 calls, 730,425.158ms for the reverted context candidate. No final comparison or new held-out case followed failed readiness. Retained code passed 14,157 tests with 88.70% coverage and the 200-file package check. The final source/publication pointer is `outputs/QUERY-REPAIR-PUBLICATION.json`, created after documentation commit; do not infer its state here.

## Preceding completed facet phase

The starting publication for the renewed repair was draft [PR #1](https://github.com/amipcoaching2027/last30days-skill/pull/1), source `a5ad0a9`. Its December 6 comparison failed the combined target: optimized 14/15, 12 semantic callbacks, 268.3s mean versus original 9/15, 3 semantic callbacks and 81.9s mean. Both recovered 5/5 on that phase's fresh case. No default promotion, release or merge followed. New publication status is recorded separately in the external ledger below.

The December 8 repair froze runtime `6e6c137` and bridge `6b8210a`. Optional `--coverage-mode facets` adds independent per-question completeness to existing batch judgment; the development bridge's `--retrieval-mode concurrent` overlaps native/hosted acquisition and batches at most two hosted queries. Individual/model/off/serial remain defaults. All 20 executions and independently frozen grades are joined. The bounded repair failed accuracy, regression support, call-count and timing gates; see the [final comparison](../research-facet-results.md).

| Requirement | Last evidence | Remaining action |
|---|---|---|
| Recover all regression facts | E18: candidate 8/15, 11/15, 14/15; aggregate 33/45, equal to original | Failed 15/15 each and 45/45 total; no replacement or tuning |
| Retain source-supported assertions | E18: candidate 120/127 (94.5%), seven contradicted; original 108/113 (95.6%) | Failed; typed support verdicts did not ensure truth |
| Fresh-case recovery | E18: candidate 2/5 with 9/9 supported assertions; original 1/5 | Failed 5/5; support and completeness remain distinct |
| At most 11 semantic callbacks per trial | E15: 10 / 12 / 12; failed in two trials | Preserve timeouts and missing stages; the lower first count is not an optimization win |
| Retain the 515,442.487ms trial-total threshold | E15: 840,348.234 / 727,104.171 / 750,888.437ms; median 750,888.437ms, zero below | Failed; retain all three totals and complete wall time |
| Cost and exposure | E15: 773,436 candidate regression payload bytes versus 194,642 original; direct provider calls/charges zero | Hosted cost/tokens and total transport remain unknown |
| Software and operational checks | E12: 14,147 passed, 88.69% coverage; E13: 20 audited records, zero remaining issues | Go unavailable; operational validity does not establish accuracy |
| Working fork and artifacts | E10 verifies prior publication; new runtime/bridge and final report are frozen | New publication/artifact verification pending; no release, merge or default promotion |

The [December 9 execution record](20261209_execution-and-timing.md) gives exact measurement scope, audit corrections and assessment limits. The operational audit retained 78 hosted attempts, 75 successes and three timeouts in one execution; two late responses were unconsumed and one never arrived, leaving zero assessable findings in that execution. E19 additionally fails strict per-case precision: an empty answer has `null` precision. Citation verification counts are unequal-breadth lower bounds because one assessor left secondary attached targets unverified. No frozen runtime, source, answer, metric or grade changed. Never change an older key, protocol, score or answer to make a result pass. Do not feed this bank to research workers or runtime retrieval.

E11 fixes one candidate and 20 outcomes: three regression trials in both arms, then one new held-out pair. All 20 scores freeze before identity join. No output-based tuning or unplanned rerun is permitted. A failed infrastructure run stays in the record and makes the phase incomplete.

The bounded evaluation is finished and failed; no further live evaluation, output tuning or grade change is authorized in this phase. Publication/artifact status is recorded separately in the dynamic external ledger `outputs/FACET-RESEARCH-PUBLICATION.json`, created after the final source commit. Intended destinations are `outputs/facet-research-benchmark` and `outputs/last30days-facet-research-class-kit.zip`. These are future pointers at this source revision, not verified build claims; do not infer publication from this bank. The [daily log](20261208_daily-log.md) preserves that handoff.

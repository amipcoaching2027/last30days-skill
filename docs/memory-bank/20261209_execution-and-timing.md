---
title: Facet repair execution and timing evidence
date: 2026-12-09
status: failed-finite-evaluation
runtime_commit: 6e6c1374c7c2fbfa47de5ac5b7869b4f7fb58ce9
bridge_commit: 6b8210ac6c1579c7657f4dba68d5c1687b9cf802
---

# Facet repair execution and timing evidence

All 20 selected executions completed, their normalized reports froze before grading, and all 20 independent grades froze before identity join. The bounded repair **failed** the accuracy, regression support, call-count and timing gates. The source and mechanisms are implemented and software-tested; the requested research outcome remains unmet. See the [complete comparison](../research-facet-results.md).

## Evidence and mechanisms

E12 records 14,147 passing tests, 45 skips, 339 passing subtests and 88.69% coverage above the unchanged 81% floor. Fixture evaluation and MCP synchronization passed; Go/race checks were unavailable because Go was absent. These checks exercise software invariants, not answer accuracy.

The frozen runtime uses optional requested-facet completeness within the existing batch judgment. Every known question needs one bounded typed result; invalid coverage remains unresolved while valid fact judgments survive. Missing aspects enter the next extraction as task requirements and lead bounded gap-first queries. The optional bridge overlaps native and hosted acquisition, batches at most two hosted queries, preserves four logical queries total and each query's quotas, merges native evidence first in input order, and leaves page reads serial. Individual/model/off/serial remain defaults.

E13 audited 20 run records, source/context membership and request/response fingerprints with zero remaining issues. All 78 hosted callback attempts are retained: 75 succeeded and three timed out in one selected execution. E14 preserves the first audit's 11 reported issues and the later auditor corrections: original companion revision matching and public-URL fragment normalization were aligned with the frozen execution policy. Frozen runtime, sources, answers, metrics and scores were unchanged. An operational audit does not authenticate source publishers, observe every hosted search/open operation, or judge factual truth.

## Failed performance gates

E15 measures three predeclared regression trials, each containing three topics per arm:

| Trial | Original controller sum (ms) | Candidate controller sum (ms) | Candidate semantic attempts |
|---|---:|---:|---:|
| 1 | 227,872.770 | 840,348.234 | 10 |
| 2 | 282,395.484 | 727,104.171 | 12 |
| 3 | 276,160.256 | 750,888.437 | 12 |

The candidate median is 750,888.437ms against a maximum of 515,442.487ms, and zero of three trial totals fell below the threshold. Mean controller time was 257.6s per candidate regression execution versus 87.4s for original. Complete process means were 259.3s and 90.4s respectively. The at-most-11-semantic-calls-per-trial requirement failed in trials 2 and 3. Trial 1's lower count arose from failed callbacks and missing later stages; it is not an optimization win. No outcome was replaced or rerun.

The nine candidate regression executions used 34 semantic attempts and 18 hosted-web callbacks for 26 logical public queries. Original used nine semantic attempts and nine hosted-web callbacks for nine logical queries. Shared-batch waiting time is counted once per callback; native work sums are not wall latency. Observed times include hosted scheduling, stage history and file orchestration under the fixed concurrent execution plan; they do not measure isolated direct-provider performance.

## Cost and data exposure

Regression callback payloads totaled 773,436 UTF-8 bytes for candidate versus 194,642 for original. Per-execution sums of public-source excerpt bytes were 234,299 and 168,600 respectively; these are not globally deduplicated corpus or transport totals. Direct model-provider calls and charges were zero by the selected hosted execution path. Hosted tokens, subscription/compute and tool billing, host history, prompt wrappers and total transport remain unknown. Only public query/source use was authorized; host-agent file boundaries were instructed rather than enforced as separate OS sandboxes.

## Frozen quality result

E18 and E21 join the independently frozen grades to the selected outcomes:

| Measurement | Original | Facets/concurrent |
|---|---:|---:|
| Regression facts by trial | 9/15, 11/15, 13/15 | 8/15, 11/15, 14/15 |
| Regression facts, aggregate | 33/45 | 33/45 |
| Source-supported regression assertions | 108/113 (95.6%) | 120/127 (94.5%) |
| Contradicted regression assertions | 5 | 7 |
| Fresh-case recovery | 1/5 | 2/5 |
| Fresh-case supported assertions | 1/2 | 9/9 |

No candidate trial recovered 15/15. The candidate did not retain universally supported assertions, and 2/5 fresh recovery failed the required 5/5 despite all nine returned fresh-case assertions being supported. One execution retained zero assessable findings after three timeouts: two late responses remained unconsumed and the final timed-out extraction had no response. E19's additional strict per-case precision check failed; zero assertions have precision `null`, not 100%.

Two agent assessors graded disjoint opaque packets, with all scores frozen before identity join. Architecture may still be visible in answer structure, so this is partial blinding rather than an external human audit. One assessor checked primary factual support while leaving secondary attached targets unverified. The 97/113 original and 114/127 candidate verified-citation counts are lower bounds with unequal verification breadth; they do not establish a fair citation-rate advantage. No frozen grade was revised or reconciled.

## Applicability and next evidence

The finite E11 contract and E17 execution plan permitted no output-based tuning or unplanned rerun. Every selected outcome and timeout remains included. E16 verifies the 20-report normalization/index freeze; E21 verifies the all-score freeze before identity join. E22 records the final result report without copying case content here. Defaults are not promoted, and no release or merge follows. Source/artifact publication is recorded separately in the dynamic external ledger `outputs/FACET-RESEARCH-PUBLICATION.json`, created after the final source commit; intended output paths are not proof that a package was built.

E20 preserves hypotheses rather than proven fixes: hosted scheduling and extraction output size may contribute to timeouts; competing primary context may be needed for scope/exception judgments; required-aspect targeting may still consume capacity on background. The combined design changes and live scheduling prevent causal attribution. No further runtime change, evaluation or regrading occurred in this phase. Any new experiment needs separate authorization and an untouched fresh case; this phase's fresh case is now exposed.

See [current state](20261208_current-state.md), [verified invariants](20261208_verified-invariants.md), [operations handoff](20261208_operations-handoff.md) and the [evidence manifest](evidence-manifest.json). Counter-question: which serial hosted stages dominate the complete workflow after retrieval overlap, and can a simpler schedule preserve coverage? That question belongs to a future separately authorized experiment, not a change to this frozen one.

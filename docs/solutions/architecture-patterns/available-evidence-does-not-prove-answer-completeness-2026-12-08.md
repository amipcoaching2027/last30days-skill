---
title: Available evidence and supported claims do not prove answer completeness
date: 2026-12-08
category: architecture-patterns
module: skills/last30days/scripts/lib/research_controller.py
problem_type: design_decision
component: research_coverage
severity: medium
status: under-repair
source_commit: a5ad0a923aeaf0d99570c8449fa90975a44b63de
tags:
  - completeness
  - typed-judgments
  - evidence
  - evaluation
  - callback-budget
---

# Available evidence and supported claims do not prove answer completeness

## Observed problem

The December 6 compact/direct experiment retained only source-supported assertions, yet recovered 14/15 expected regression facts. A requested qualification was absent from the final answer even though the relevant source text had been supplied to extraction. The source citation cannot earn credit for a statement the answer never made.

The last complete runtime was `65fcff4`; its result is preserved in the [compact comparison](../../research-compact-results.md). This note records the engineering failure mode without copying an answer key or held-out topic into the memory bank.

## Cause and design boundary

A claim-support judgment answers whether a returned assertion is supported. It cannot establish that extraction returned every requested aspect. The previous coverage rule composed supported returned claims, pending claim verdicts and extraction-suggested gaps. An extractor that overlooks an aspect can therefore overlook its own gap as well.

More output does not by itself fix that boundary. The atomic-fact phase returned more independently judged facts but still missed expected facts, and repeated citations could exhaust the context budget. Lossless citation interning addressed that representation problem; it did not prove completeness.

## Implemented repair awaiting evaluation

The working-tree repair adds an opt-in independent typed requested-facet result to existing batch judgment over the unmodified user request, bounded evidence and returned claims. `--coverage-mode facets` requires batch judgment; off remains the default. Code requires every known question ID exactly once with a `complete`, `incomplete` or `insufficient_evidence` result. Missing or malformed completeness cannot resolve the question, while independently valid claim verdicts survive. Up to eight bounded missing aspects guide next extraction and gap-first queries; overflow is explicit and unresolved rather than silently truncated. These task requirements cannot become approved facts or source-access permission.

The design uses an existing semantic request without another serial model stage. An optional controller `search_many` adapter and development-bridge concurrent mode overlap independent native/hosted acquisition, with at most two hosted queries per batch, the same four-logical-query total and per-query quotas, deterministic native-first merging and serial page reads. Shared waits must be deduplicated in accounting. Implemented interfaces have focused software checks; the final source/test freeze and live outcome are pending. Exact quote/source membership, call/context/source limits, authorization, effects, tests and release approval remain separate controls.

## Acceptance evidence

Use generic tests that distinguish a valid partial answer from a complete answer, reject malformed or unknown coverage IDs, preserve backward-compatible defaults, and require fresh support after retrieval changes. Do not encode the failed benchmark's answer as a topic-specific rule.

Then execute the newly frozen comparison: one candidate, three regression trials in both arms and one fresh pair, 20 outputs total. Require 15/15 every trial, 45/45 overall, full assertion support, at most 11 semantic callbacks per trial and 5/5 fresh recovery. The median summed controller time must be at most 515,442.487ms and at least two trial totals must fall below it. Measure semantic calls, hosted-web queries and callbacks, complete wall time, serialized bytes and public-evidence exposure. Preserve every failure without unplanned reruns or output tuning. The old result was 12 semantic callbacks and 268.3s mean; a typed completeness field alone is not a demonstrated speed improvement.

See the [memory decision record](../../memory-bank/20261208_decisions.md), [attempt history](../../memory-bank/20261208_attempt-history.md), and [operations handoff](../../memory-bank/20261208_operations-handoff.md). Each future claim of resolution needs a source revision, test result and independent evaluation pointer.

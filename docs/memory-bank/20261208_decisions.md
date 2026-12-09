---
title: Research workflow decision record
date: 2026-12-08
status: implemented-awaiting-evaluation
---

# Research workflow decision record

| Decision | Status and basis | Regression guard / revisit condition |
|---|---|---|
| Keep individual judgment and model planning as defaults | Implemented before E06; combined batch/direct target was not met | Promotion requires representative accuracy, complete latency, cost and exposure evidence, plus release approval |
| Judge returned facts independently | Implemented in `95c98c2`, retained in `65fcff4` | Distinct code-assigned IDs and per-fact source/quote membership; neighboring verdicts must not confer approval |
| Intern repeated literal citation pairs | Implemented in `65fcff4`; E09 preserves the prior overflow input losslessly | Expand to identical per-fact citation order/duplicates; use only if both serialized characters and UTF-8 bytes shrink; preserve cited spans |
| Preserve all failed and interrupted attempts | E01–E06 and E04–E05 remain separate | Exclusive selected-run directories, failed-time record, all-output completeness before quality join |
| Keep this memory bank outside research inputs | Implemented as `docs/memory-bank/`; no runtime hook or index | No gold, held-out content, credentials or private corpus; documentation must not become a source-search corpus |
| Check requested-facet completeness alongside claim support | Implemented in working tree; final source/test freeze pending | Opt-in facets requires batch, all known question IDs exactly once, bounded complete/incomplete/insufficient-evidence results; invalid coverage cannot resolve questions or erase valid claim judgments |
| Overlap independent retrieval work within existing limits | Implemented in working tree; live effects pending | Opt-in bridge concurrent mode, at most two queries per hosted batch and four logical queries total; native-first ordered merge, separate callback/query counts, shared timing deduplicated; page reads remain serial |
| Evaluate one candidate across fixed repeated trials | E11 contract established before live output | 18 regression plus two fresh outputs; 15/15 every trial, 45/45 total, 100% support, at most 11 semantic callbacks per trial, median summed controller time at most 515,442.487ms and at least two totals below; no unplanned rerun or output tuning |

The last complete evidence is E06: 14/15, 12 semantic callbacks, 268.3s mean, 73/73 source-supported retained regression assertions. It does not validate the new implemented options. Their accuracy, complete latency, cost and data exposure remain pending. E06's 268,126 serialized payload bytes are an exposure/cost proxy; hosted cost/tokens and total transport are unknown. The direct provider API path remained unused.

The distinction that drives the new design is [truth versus completeness](20261208_verified-invariants.md): approving every returned fact does not establish that every requested aspect was returned. A stronger completeness judgment also does not authorize source access, actions, or release.

See [attempt history](20261208_attempt-history.md) for rejected hypotheses and [operations handoff](20261208_operations-handoff.md) for how a proposal becomes a measured decision. Counter-question: what evidence would require reverting a neutral speed change rather than keeping its maintenance cost?

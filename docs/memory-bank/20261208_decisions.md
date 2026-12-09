---
title: Research workflow decision record
date: 2026-12-08
updated: 2026-12-09
status: failed-finite-evaluation
---

# Research workflow decision record

| Decision | Status and basis | Regression guard / revisit condition |
|---|---|---|
| Keep individual judgment and model planning as defaults | Implemented before E06; combined batch/direct target was not met | Promotion requires representative accuracy, complete latency, cost and exposure evidence, plus release approval |
| Judge returned facts independently | Implemented in `95c98c2`, retained in `65fcff4` | Distinct code-assigned IDs and per-fact source/quote membership; neighboring verdicts must not confer approval |
| Intern repeated literal citation pairs | Implemented in `65fcff4`; E09 preserves the prior overflow input losslessly | Expand to identical per-fact citation order/duplicates; use only if both serialized characters and UTF-8 bytes shrink; preserve cited spans |
| Preserve all failed and interrupted attempts | E01–E06 and E04–E05 remain separate | Exclusive selected-run directories, failed-time record, all-output completeness before quality join |
| Keep this memory bank outside research inputs | Implemented as `docs/memory-bank/`; no runtime hook or index | No gold, held-out content, credentials or private corpus; documentation must not become a source-search corpus |
| Check requested-facet completeness alongside claim support | Implemented in frozen `6e6c137`; E12 software checks passed; E18 quality gates failed | Opt-in facets requires batch, all known question IDs exactly once, bounded complete/incomplete/insufficient-evidence results; invalid coverage cannot resolve questions or erase valid claim judgments; do not infer truth/completeness from typed shape |
| Overlap independent retrieval work within existing limits | Implemented in frozen bridge `6b8210a`; E13 operational checks passed; E15 timing gates failed | Opt-in bridge concurrent mode, at most two queries per hosted batch and four logical queries total; native-first ordered merge, separate callback/query counts, shared timing deduplicated; page reads remain serial |
| Evaluate one candidate across fixed repeated trials | E11 contract established before live output | 18 regression plus two fresh outputs; 15/15 every trial, 45/45 total, 100% support, at most 11 semantic callbacks per trial, median summed controller time at most 515,442.487ms and at least two totals below; no unplanned rerun or output tuning |

E18 is the latest quality join: candidate 8/15, 11/15 and 14/15 versus original 9/15, 11/15 and 13/15; both 33/45 aggregate. Candidate support was 120/127 (94.5%), with seven contradicted assertions, versus original 108/113 (95.6%). Candidate fresh recovery 2/5 failed 5/5 despite 9/9 supported assertions. E19's strict per-case precision requirement also failed; an empty answer has null precision. E15 records semantic attempts 10/12/12 and controller totals 840,348.234/727,104.171/750,888.437ms; median 750,888.437ms, zero below threshold. Mean time was 257.6s candidate versus 87.4s original. Payload bytes were 773,436 versus 194,642; hosted cost/tokens and transport are unknown, and direct provider APIs were unused. No default promotion or new evaluation follows this failed phase. See [execution evidence](20261209_execution-and-timing.md) and [final comparison](../research-facet-results.md).

The distinction that drives the new design is [truth versus completeness](20261208_verified-invariants.md): approving every returned fact does not establish that every requested aspect was returned. A stronger completeness judgment also does not authorize source access, actions, or release.

See [attempt history](20261208_attempt-history.md) for rejected hypotheses and [operations handoff](20261208_operations-handoff.md) for how a proposal becomes a measured decision. Counter-question: what measured harm would justify removing an opt-in whose structural safeguards pass but whose research outcome failed?

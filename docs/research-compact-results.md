# Compact/direct atomic research comparison — infrastructure recovery

**The candidate missed one or more predeclared gates; the requested combined accuracy/speed target remains unresolved.** The compact/direct candidate recovered **14/15 regression facts**, with **12 semantic callbacks** and **268.3 seconds** mean controller wall time. The contemporary original one-pass reference recovered **9/15**. All earlier failed experiments remain preserved: initial batch 12/15, gap-retention repair 13/15, and atomic batch 13/15 plus 0/5 on its fresh case after context overflow.

The preceding compact execution was interrupted externally: five complete outputs, one terminated process at its final judgment callback, and two unstarted arms. It remains INCOMPLETE and unscored. A separately recorded, bounded infrastructure recovery used the same runtime, topics, rubric, budgets and prompts with eight fresh workers. The interrupted work is preserved as incurred effort; its unknown failed elapsed time is not replaced with zero. No accuracy feedback was used for this restart.

Individual judgment and model planning remain the defaults. Batch judgment and direct planning are explicit experimental options. This bounded classroom evaluation does not establish general accuracy or production readiness.

## Contemporary three-topic comparison

| Measurement | Original one-pass | Compact/direct batch |
|---|---:|---:|
| Expected facts recovered | 9/15 | 14/15 |
| Source-supported assertions | 44/44 | 73/73 |
| Verified attached citations | 36/44 | 73/73 |
| Macro F1 | 0.737 | 0.963 |
| Semantic callbacks | 3 | 12 |
| Hosted web callbacks | 3 | 9 |
| Total hosted callbacks | 6 | 21 |
| Independent judgment items | 0 | 83 |
| Serialized callback payload bytes | 64,863 | 268,126 |
| Literal citation interning saved bytes | 0 | 5,637 |
| Public source URLs (sum per case) | 14 | 26 |
| Unique evidence UTF-8 bytes (sum per case) | 57,306 | 80,916 |
| Mean controller wall seconds | 81.9 | 268.3 |
| Mean whole-process wall seconds | 82.2 | 268.6 |

Both columns are fresh observations in this phase. The original pins unchanged upstream retrieval with controlled one-pass ChatGPT extraction; it does not reproduce every original slash-command host. The previous individual reference was **14/15**, **42 semantic callbacks** and **361.5s** mean controller time, executed in the preceding phase. It is explicitly noncontemporary. Earlier 31-call/295.6s individual measurements are historical context and are not pooled with these runs.

## Fresh held-out pair

T7 examines Docker Engine bind mounts, Docker-managed volumes, existing target content, access defaults/options, and the daemon host. Its five-fact key and protocol froze before any output; it was not used for runtime tuning. Exposed T4/T5/T6 were excluded as fresh validation.

| Measurement | Original one-pass | Compact/direct batch |
|---|---:|---:|
| Expected facts recovered | 5/5 | 5/5 |
| Source-supported assertions | 24/24 | 15/15 |
| Verified attached citations | 24/24 | 15/15 |
| Macro F1 | 1.000 | 1.000 |
| Semantic callbacks | 1 | 2 |
| Hosted web callbacks | 1 | 1 |
| Total hosted callbacks | 2 | 3 |
| Independent judgment items | 0 | 11 |
| Serialized callback payload bytes | 22,636 | 45,233 |
| Literal citation interning saved bytes | 0 | 541 |
| Public source URLs (sum per case) | 10 | 7 |
| Unique evidence UTF-8 bytes (sum per case) | 14,123 | 17,811 |
| Mean controller wall seconds | 104.9 | 123.5 |
| Mean whole-process wall seconds | 105.2 | 123.8 |

## Predeclared gates

- FAIL — `development_15_of_15`
- FAIL — `development_semantic_calls_at_most_11`
- PASS — `development_supported_precision_100_percent`
- PASS — `development_wall_faster_than_previous_individual`
- FAIL — `development_wall_no_worse_than_prior_repair`
- PASS — `heldout_5_of_5`
- PASS — `heldout_supported_precision_100_percent`

The speed gate retains the prior repair's maximum 11 semantic callbacks and 515,442.487ms summed controller time over three topics (171.8s mean), and requires lower controller time than the previous individual phase. Whole-process time includes snapshot/bootstrap overhead. Every selected run is retained. This recovery matrix was separately frozen before execution, with no repeats within it, best-output selection, output-based tuning or further recovery. It repeats the interrupted comparison and preserves that ancestry; it does not erase earlier effort.

## Observed performance limit

Regression hosted web callbacks used 366.9s of summed time, and extraction plus judgment used 377.5s. Native retrieval and page reads used 60.4s. These are measured stage totals, not isolated causal effects. The three regression runs each needed two extraction/judgment rounds, so direct planning produced 12 semantic callbacks; the <=11-call gate requires at least one earlier stop. Source retrieval and model scheduling remain material latency costs.

The interrupted parent phase is adverse evidence too: its two complete optimized arms alone used 542.362s of controller time, above the 515.442s three-topic limit, before counting the interrupted third arm. The recovery does not erase this bound. Per-case source URL/unique evidence byte totals in the tables do not deduplicate across topics or measure actual transport.

## Per-case findings

| Case | Arm | Expected facts | Supported assertions | Semantic calls | Controller seconds |
|---|---|---:|---:|---:|---:|
| T1 | original | 4/5 | 21/21 | 1 | 100.4 |
| T1 | batch | 5/5 | 25/25 | 4 | 240.8 |
| T2 | original | 2/5 | 13/13 | 1 | 75.5 |
| T2 | batch | 5/5 | 33/33 | 4 | 308.7 |
| T3 | original | 3/5 | 10/10 | 1 | 69.8 |
| T3 | batch | 4/5 | 15/15 | 4 | 255.4 |
| T7 | original | 5/5 | 24/24 | 1 | 104.9 |
| T7 | batch | 5/5 | 15/15 | 2 | 123.5 |

Recall uses the same frozen fifteen regression facts and binary grading rules as earlier phases, plus five separately verified fresh facts. Precision counts every eligible factual assertion, including qualifications and premises. Attached-citation verification is separate from truth verified by an authoritative alternative. Empty output has null precision. Extra true facts cannot increase the fixed recall denominator. F1 is macro-averaged over the cases.

## Remaining accuracy gap

The only missed regression fact was the PostgreSQL 18 default for `io_method`. The answer described `worker` as an available option/mechanism but did not explicitly identify it as the default. The necessary default text was present in E0009 of the second extraction input, from the version 18 configuration reference. This was a requested-facet omission, not a false retained assertion. The frozen rubric cannot import a missing assertion from its citation. GAP-DIAGNOSIS.json records the request hash and source pointer.

Independent fact IDs protect a supported returned fact from a neighboring verdict. They do not prove that extraction covered every requested facet. No runtime, prompt, source selection, answer or score was changed after this observation.

## Implementation and context regression

Code validates bounded groups of independent extracted facts and assigns separate IDs, so each returned fact receives its own contextual verdict in one batch call. Structured output alone does not prove complete decomposition or truth. Authorization, exact quote/source membership, budgets, side effects and release approval remain separate controls. Prior supported facts are context, never automatic inherited approval.

The new representation interns repeated literal(evidence_id,quote) pairs in a code-owned citation table. Each judgment input expands losslessly to the same per-fact citations; reports retain inline citations. The controller uses interning only when both serialized characters and UTF-8 bytes shrink. It protects the same mandatory cited-span union and competing source context under the unchanged 24,000-character cap. Unique essential overflow still fails visibly. No inference cache or inherited verdict shortcuts were added.

An offline replay of the exposed prior Git-worktree overflow preserved all 36 facts and every literal citation pair/cited span while fitting 47,752 inline characters into 23,959 encoded characters. This encoding regression used zero inference calls and is not an accuracy or latency result. The fresh evaluation above independently measures the combined candidate.

Optional direct planning seeds the full untouched user topic as the first question and a bounded initial query without a planning callback. Model planning remains available and default. Generic soft 6–12 essential-fact guidance requests all facets and qualifiers; it does not hard-truncate facts or relax judgment criteria. Limits remain six groups of six facts, 2,000 total text characters/group, four distinct citation pairs/group in the bridge, two rounds, four searches, six page reads, 40 evidence rows, 24 semantic call budget and 600 seconds/arm. No source/context/deadline cap increase was used.

These typed, narrow judgments were reviewed using the installed TypeSafe AI skill and its [building guide](https://docs.typesafe.ai/concepts/how-to-build-with-system-one) and [citation-check pattern](https://docs.typesafe.ai/cookbooks/citation_check). No TypeSafe API or new provider dependency was added. Planning, representation, prompt and retrieval/scheduling differences changed together, so this experiment cannot attribute effects to one change alone.

## Cost, data exposure and assessment limits

Hosted ChatGPT/Codex agents supplied inference with no model override. No paid/model-provider API, credentials or model downloads were used. Direct model API charges are recorded as 0 from the execution path, without an independent billing audit. Hosted subscription/compute, tool billing and tokens remain unknown. Calls and serialized UTF-8 bytes are cost proxies, not dollar savings; they exclude developer/evaluator work, trusted wrappers, retained host history, tool traffic and transport. A hosted web callback may contain several search/open operations.

Only public query/source material was authorized. Logs preserve evidence URLs/hashes, unique excerpt bytes, context omissions and stage times. Citation interning removes repeated serialization while preserving unique cited content; it does not prove less unique data was exposed. Per-agent file boundaries were instructed rather than OS-enforced. Source lane configuration does not establish successful source coverage; native retrieval and page failures remain in the evidence. Public background documents can have old/unknown dates.

All eight score records and artifact hashes froze before identities were joined. Normalization preserves exact final assertion text and attached targets. Labels are opaque, but answer length/structure can reveal the architecture. A separate agent authored the key and verified assertions against primary sources; this is agent-assisted partial blinding rather than an external human audit. One observation/arm/case gives no confidence interval or general latency guarantee. Shared hosted scheduling/live web affect elapsed time. Exposed cases and answer keys must never be reused as fresh validation.

## Software and artifacts

Full suite: **14,051 passed, 45 skipped, 339 passing subtests; 88.67% coverage**, above the unchanged 81% floor. The offline fixture suite passed. Synthetic infrastructure checks verified exclusive launch, failed-time retention, all-eight completeness, duplicate-ID rejection and exact assertion/citation normalization; those checks measure no research accuracy. MCP synchronization succeeded. Go/race checks were unavailable because Go is not installed on PATH.

Runtime `65fcff45df0078afd9a2094e501f0814cf231ddf`; bridge `095afc516301ba1bf48a07c1f174136f8adcabc3`; original engine `f9dadcaf1797cf5ed38f2c1eb50841f37c2d46c7` and baseline controller `1e06131e7c804fc02c0888af68ed2ba56cbf7e7d`. The 200-file skill matches the runtime. The class kit includes complete tracked source, frozen protocols/maps/scores, raw callbacks/evidence, whole-process lifecycles, tests/logs and all prior failed phases with checksums. The callback bridge requires a hosted agent to respond; it is not automatic ChatGPT account integration. The offline demo is a workflow demonstration, not an accuracy test.

[Working fork](https://github.com/amipcoaching2027/last30days-skill/tree/feat/adaptive-research) · [Draft PR](https://github.com/amipcoaching2027/last30days-skill/pull/1). No release or upstream merge was performed.

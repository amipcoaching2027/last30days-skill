# Atomic-fact research comparison

**The candidate did not pass every predeclared evaluation gate; the full target remains unresolved.** The atomic batch recovered **13/15 regression facts**, compared with **14/15** for the contemporary previous individual version and **13/15** for the original one-pass reference. It used **15 semantic callbacks** and averaged **295.6 seconds** of controller wall time. The earlier failed batch phases remain preserved at 12/15 and 13/15; this experiment does not replace their results.

Individual judging remains the default. Atomic batch is explicit experimental opt-in. This small, agent-assisted classroom evaluation does not establish general accuracy or production readiness.

## Contemporary three-topic comparison

| Measurement | Original one-pass | Previous individual | Atomic batch |
|---|---:|---:|---:|
| Expected facts recovered | 13/15 | 14/15 | 13/15 |
| Source-supported assertions | 47/47 | 79/79 | 64/64 |
| Verified attached citations | 47/47 | 78/79 | 64/64 |
| Macro F1 | 0.926 | 0.963 | 0.926 |
| Semantic callbacks | 3 | 42 | 15 |
| Hosted web callbacks | 3 | 7 | 8 |
| Total hosted callbacks | 6 | 49 | 23 |
| Independent judgment items | 0 | 33 | 94 |
| Serialized callback payload bytes | 67,462 | 896,658 | 279,028 |
| Mean controller wall seconds | 103.3 | 361.5 | 295.6 |
| Mean whole-process wall seconds | 103.6 | 361.8 | 296.1 |

Original and individual were executed again in this phase. The original reference pins unchanged upstream engine retrieval plus one controlled ChatGPT extraction; it is not every original slash-command host experience. Individual pins the previous runtime; batch uses the new extraction protocol. Planning, text structure, retrieval observations and scheduling can differ, so this does not isolate batching as a causal intervention.

## Fresh held-out pair

T6 investigates Git linked worktrees: shared/worktree-specific state, checkout safeguards, and move/remove restrictions. It was not used for runtime tuning. T4 and T5 are exposed historical cases and were excluded as fresh validation.

| Measurement | Original one-pass | Atomic batch |
|---|---:|---:|
| Expected facts recovered | 1/5 | 0/5 |
| Source-supported assertions | 4/4 | 0/0 |
| Verified attached citations | 4/4 | 0/0 |
| Macro F1 | 0.333 | 0.000 |
| Semantic callbacks | 1 | 4 |
| Hosted web callbacks | 1 | 3 |
| Total hosted callbacks | 2 | 7 |
| Independent judgment items | 0 | 20 |
| Serialized callback payload bytes | 23,790 | 65,505 |
| Mean controller wall seconds | 82.4 | 278.9 |
| Mean whole-process wall seconds | 82.8 | 279.1 |

## Predeclared gates

- FAIL — `development_15_of_15`
- FAIL — `development_semantic_calls_at_most_11`
- PASS — `development_supported_precision_100_percent`
- PASS — `development_wall_faster_than_contemporary_individual`
- FAIL — `development_wall_no_worse_than_prior_repair`
- FAIL — `heldout_5_of_5`
- FAIL — `heldout_supported_precision_100_percent`

The speed target retains the previous repair's 11 semantic calls and 515,442.487ms summed controller time over three topics, and requires batch to beat the contemporary individual controller time. Historical 31-call/295.6-second observations are context, not contemporary controls. Whole-process time additionally includes snapshot/bootstrap overhead and is reported separately. Single observations provide no latency confidence interval or general speed guarantee.

## Per-case findings

| Case | Arm | Expected facts | Supported assertions | Semantic calls | Controller seconds |
|---|---|---:|---:|---:|---:|
| T1 | original | 4/5 | 21/21 | 1 | 117.0 |
| T1 | individual | 5/5 | 18/18 | 14 | 372.7 |
| T1 | batch | 4/5 | 16/16 | 5 | 277.3 |
| T2 | original | 4/5 | 14/14 | 1 | 77.8 |
| T2 | individual | 5/5 | 43/43 | 15 | 317.0 |
| T2 | batch | 5/5 | 30/30 | 5 | 314.6 |
| T3 | original | 5/5 | 12/12 | 1 | 115.0 |
| T3 | individual | 4/5 | 18/18 | 13 | 394.9 |
| T3 | batch | 4/5 | 18/18 | 5 | 294.8 |
| T6 | original | 1/5 | 4/4 | 1 | 82.4 |
| T6 | batch | 0/5 | 0/0 | 4 | 278.9 |

Recall uses the same frozen fifteen regression facts and binary rules as the preceding evaluations. The new case adds five separately verified facts. Precision covers every eligible atomic assertion, including factual premises and qualifications, rather than model verdict counts. Citation verification is a separate measure; unavailable attached targets receive no verified-citation credit even when an authoritative alternative verifies truth. Extra true facts cannot increase fixed recall denominators. F1 is macro-averaged over cases; equal five-fact case denominators make aggregate recall equal macro recall.

## What changed

The extractor now supplies bounded groups of independent facts. Code validates each group and assigns separate IDs before the existing judgment stage. One batch call independently assesses all eligible returned facts; a separated fact can survive a neighboring fact’s insufficient verdict. The structure does not prove that the model decomposed every assertion correctly. The judge cannot rewrite or manufacture additional facts. Exact source quotation, actual extraction-context membership, fresh contextual judgments, source restrictions, budgets and side effects remain separate controls. Prior supported facts remain context, never automatically inherited approval.

There are at most six groups with six facts each (36 judgment IDs per round). Each group retains the previous 2,000-character total text envelope and four distinct citation-pair bridge envelope. Output unit/count changes are explicit; repeated quotes can increase serialization. Context stays at 24,000 characters, responses at 256KiB, and searches/pages/rounds/callback/deadline limits are unchanged. Essential overflow fails visibly. No extra semantic stage, provider dependency or TypeSafe API was added. The protocol follows narrow typed judgments with independent questions over shared state; see [TypeSafe's building guide](https://docs.typesafe.ai/concepts/how-to-build-with-system-one) and [citation-check pattern](https://docs.typesafe.ai/cookbooks/citation_check).

## Observed remaining failures

The batch recovered4/5 on CPython,5/5 on SQLite, and4/5 on PostgreSQL. The original recovered4/5,4/5 and5/5 respectively; individual recovered5/5,5/5 and4/5. All retained regression assertions were source-supported, but answer completeness still missed two expected facts.

The fresh Git worktree answer reached36returned facts. Repeated inline citation quotes made its final judgment payload exceed the24,000-character limit; the controller stopped with `max_context_chars`, leaving no supported final findings and0/5 recall. Empty output has null precision, not100%precision. This is a context-representation failure, not evidence that the task has no answer. Its failed artifact remains in the score and timing totals.

The separate subsequent fix interns repeated exact citation pairs and offers direct initial planning. It does not alter this phase’s candidate, scores, failures or frozen protocol.

## Cost, exposure and evaluation limits

Hosted ChatGPT/Codex agents supplied callbacks with no model override. No paid/model-provider API, credential or model download was used. Direct model API charges are recorded as0 from the execution path, without an independent billing ledger. Hosted subscription, compute, tool billing and tokens are unknown. Calls and payload bytes are cost proxies, not measured dollar savings. Counts exclude developer/evaluator work; one hosted web callback may contain several search/open operations. Payload bytes omit trusted wrappers, retained host context, tool traffic and transport.

Public query text, URLs, source hashes, unique evidence bytes, omitted context rows and stage times are preserved. Per-agent filesystem restrictions were instructed rather than hardened OS sandboxes. Configured source lanes do not prove successful coverage; native failures and timeouts are retained. Public background documentation may have old/unknown dates. Source observations are hashed but not independently authenticated snapshots.

One candidate and exactly eleven selected outputs were frozen before execution; no full-arm repeats, best-output selection or output-based tuning. All eleven score records and artifact hashes froze before identities were joined. Normalized outputs preserve assertion text and attached targets. Labels were opaque, but atom structure/length can reveal architecture. A separate agent authored the immutable key and verified assertions against primary sources; this is agent-assisted assessment rather than an external human audit. Exposed keys must never be reused as fresh held-out cases.

## Software and reproduction

Full suite: **14,015 passed, 45 skipped, 339 passing subtests; 88.67% coverage**, above the unchanged81% floor. The offline fixture suite passed. Synthetic bookkeeping checks verify failed-attempt retention, no repeat launch, duplicate-ID rejection and citation-target normalization; they measure no research accuracy. MCP engine synchronization succeeded. Go/race checks were unavailable because Go is not installed onPATH.

The 200-file skill archive matches runtime `95c98c21793d7cee8adade9f7965e1ad48063c74`; harness `2e5790fbb7476c06dc21dadfe7a973ae29d02cc8`. The previous individual runtime is `1e06131e7c804fc02c0888af68ed2ba56cbf7e7d`; original engine `f9dadcaf1797cf5ed38f2c1eb50841f37c2d46c7`. Source/archive hashes, protocols, all raw requests/responses, lifecycle timings, normalized answers, scores and logs accompany the class kit. The file callback bridge requires a hosted agent to respond; it is not automatic ChatGPT account integration. `--demo` is an offline scripted workflow demonstration, not an accuracy test.

[Working fork](https://github.com/amipcoaching2027/last30days-skill/tree/feat/adaptive-research) · [Draft PR](https://github.com/amipcoaching2027/last30days-skill/pull/1). No release or upstream merge was performed.

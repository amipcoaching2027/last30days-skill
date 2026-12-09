# Facet coverage and concurrent retrieval comparison

**The combined accuracy/speed target remains unmet; one or more predeclared gates failed.** One fixed candidate and the original ran three predeclared regression trials plus one fresh held-out pair: twenty selected outputs, all retained and scored before identity join. Defaults remain individual/model/off/serial; experimental modes require explicit selection. No release or default promotion follows.

## Three contemporary trials

| Trial | Arm | Facts | Supported assertions | Verified attached citations | Semantic calls | Web callbacks | Mean seconds | Trial sum seconds |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | original | 9/15 | 29/30 | 20/30 | 3 | 3 | 76.0 | 227.9 |
| 1 | batch | 8/15 | 25/25 | 25/25 | 10 | 6 | 280.1 | 840.3 |
| 2 | original | 11/15 | 41/42 | 39/42 | 3 | 3 | 94.1 | 282.4 |
| 2 | batch | 11/15 | 37/42 | 33/42 | 12 | 6 | 242.4 | 727.1 |
| 3 | original | 13/15 | 38/41 | 38/41 | 3 | 3 | 92.1 | 276.2 |
| 3 | batch | 14/15 | 58/60 | 56/60 | 12 | 6 | 250.3 | 750.9 |

The candidate trial sums were 840.3s, 727.1s, 750.9s; median 750.9s, range 727.1–840.3s. The unchanged speed threshold is 515.442487s per three-case trial: median at most that value and at least two trial sums strictly below. Semantic calls must be at most 11 in every trial. Every trial requires 15/15 facts; 45/45 aggregate alone cannot hide a failed trial.

## All nine regression answers per arm

| Measurement | Original one-pass | Facets/concurrent |
|---|---:|---:|
| Expected facts | 33/45 | 33/45 |
| Supported assertions | 108/113 | 120/127 |
| Verified attached citations | 97/113 | 114/127 |
| Macro F1 | 0.813 | 0.772 |
| Semantic callbacks | 9 | 34 |
| Hosted web callbacks | 9 | 18 |
| Hosted logical web queries | 9 | 26 |
| Total hosted callbacks | 18 | 52 |
| Serialized payload UTF-8 bytes | 194,642 | 773,436 |
| Literal citation interning saved bytes | 0 | 10558 |
| Mean controller seconds | 87.4 | 257.6 |
| Mean whole-process seconds | 90.4 | 259.3 |

These are exposed regression cases. The original pins unchanged upstream retrieval with controlled one-pass ChatGPT extraction, rather than every original slash-command host. The combined source/prompt/planning/schema/retrieval changes and live hosted scheduling prevent isolated causal attribution. Three observations describe variability; they do not establish population accuracy, confidence bounds or general latency guarantees.

## Fresh held-out pair

T8's five-fact key and neutral public prompt froze before source release; the runtime developers did not receive its topic before source/configuration/prompt freeze. It was executed once per arm after regression execution, without tuning or replacements. Now exposed, it cannot be reused as a fresh held-out case.

| Arm | Facts | Supported assertions | Verified attached citations | Semantic calls | Controller seconds |
|---|---:|---:|---:|---:|---:|
| original | 1/5 | 1/2 | 1/2 | 1 | 65.8 |
| batch | 2/5 | 9/9 | 9/9 | 4 | 200.3 |

## Predeclared gates

- FAIL: `all_three_trials_15_of_15`
- FAIL: `at_least_two_trial_times_within_target`
- FAIL: `development_45_of_45`
- FAIL: `development_supported_precision_100_percent`
- FAIL: `every_trial_at_most11_semantic_callbacks`
- FAIL: `heldout_5_of_5`
- PASS: `heldout_supported_precision_100_percent`
- FAIL: `median_trial_time_at_most515442_487ms`

## What changed

Independent typed requested-aspect completeness results share the existing batch call with independent per-fact support verdicts. An answer cannot become complete merely because every returned fact is supported. Missing aspects guide the existing bounded follow-up/extraction steps. Invalid coverage leaves questions unresolved while retaining independently valid claim verdicts. No topic-specific answers or source URLs were added.

Optional search_many reserves each logical search under the original quota. Concurrent retrieval overlaps native subprocesses and hosted web work, merges native-first in deterministic input order, and combines up to two follow-up queries per hosted callback. Each query keeps its two-search/three-open/six-row budget; total logical queries remain four. Pages stay serial. Failed waits/native attempts remain counted. Shared hosted batch time is counted once in callback events; summed native elapsed is work, not wall time. There is no new provider/API dependency or model download.

## Cost, exposure and assessment limits

ChatGPT/Codex supplied hosted inference with no model override, credentials or paid/model-provider API. Direct model API calls/charges are zero by the execution path, without a separate billing audit. Hosted subscription/compute, tool billing, model identity and tokens remain unknown. Calls and payload bytes are proxies, not dollar savings; they exclude engineering/evaluation, trusted wrappers, retained host context, transport and tool traffic. A web callback can contain several search/open operations.

original: 42 public URLs and 168,600 unique excerpt bytes, summed per case; batch: 97 public URLs and 234,299 unique excerpt bytes, summed per case. Only public queries/evidence were authorized. No private corpus, XERJ, indexing or memory-bank retrieval was used. Per-agent file boundaries were instructed, not independently OS-sandboxed. Source configuration does not imply source success; availability failures and old/unknown source dates remain visible in raw evidence.

All twenty normalized assertions and attached targets were preserved verbatim and frozen before grading. Original projection includes all structurally valid final claims; candidate projection includes structurally valid supported final facts. Intermediate/open/rejected propositions are omitted consistently with each workflow's endorsed answer. Two agent assessors received disjoint opaque packets; all twenty grades froze before identity join. Labels were opaque but structure could reveal architecture. This is agent-assisted partial blinding, not an external human audit. Factual support and directly attached citation verification remain separate.

## Every selected output

| Run | Trial | Topic | Arm | Facts | Supported assertions | Semantic calls | Controller seconds |
|---|---|---|---|---:|---:|---:|---:|
| P14 | 1 | T1 | original | 4/5 | 12/12 | 1 | 75.2 |
| P72 | 1 | T1 | batch | 5/5 | 20/20 | 4 | 245.6 |
| P36 | 1 | T2 | batch | 3/5 | 5/5 | 4 | 183.8 |
| P85 | 1 | T2 | original | 2/5 | 12/13 | 1 | 70.6 |
| P48 | 1 | T3 | original | 3/5 | 5/5 | 1 | 82.0 |
| P63 | 1 | T3 | batch | 0/5 | 0/0 | 2 | 410.9 |
| P29 | 2 | T1 | batch | 5/5 | 19/19 | 4 | 265.2 |
| P91 | 2 | T1 | original | 4/5 | 17/17 | 1 | 108.1 |
| P57 | 2 | T2 | original | 4/5 | 14/15 | 1 | 87.3 |
| P16 | 2 | T2 | batch | 2/5 | 6/11 | 4 | 180.5 |
| P74 | 2 | T3 | batch | 4/5 | 12/12 | 4 | 281.5 |
| P38 | 2 | T3 | original | 3/5 | 10/10 | 1 | 87.0 |
| P82 | 3 | T1 | original | 4/5 | 18/18 | 1 | 110.8 |
| P45 | 3 | T1 | batch | 5/5 | 25/25 | 4 | 292.1 |
| P68 | 3 | T2 | batch | 5/5 | 22/24 | 4 | 266.6 |
| P23 | 3 | T2 | original | 5/5 | 8/11 | 1 | 90.2 |
| P96 | 3 | T3 | batch | 4/5 | 11/11 | 4 | 192.3 |
| P51 | 3 | T3 | original | 4/5 | 12/12 | 1 | 75.1 |
| P34 | heldout | T8 | original | 1/5 | 1/2 | 1 | 65.8 |
| P79 | heldout | T8 | batch | 2/5 | 9/9 | 4 | 200.3 |

## Preserved history and software

Earlier candidates remain failed and separate: initial batch 12/15, gap-retention 13/15, atomic 13/15 with a failed fresh case, interrupted compact phase INCOMPLETE/unscored, and compact recovery 14/15 with 12 semantic calls and 268.3s mean. That recovery's original 9/15/81.9s and both 5/5 held-out scores are historical references, not pooled into the new comparison. All frozen keys, scores, protocols, failures and elapsed-time lower bounds remain unchanged.

Full suite: 14,147 passed, 45 skipped, 339 passing subtests; 88.69% coverage, above the unchanged 81% floor. Offline fixture evaluation and MCP engine synchronization passed. Go/race checks were unavailable because Go was absent on PATH. Synthetic-only helper checks verify complete terminal lifecycles, preserved failures/unknown elapsed, once-only launches, all 20 score freeze, unique identity joins, exact trial membership, measurement hashes and verbatim normalization; they do not measure research accuracy.

Runtime `6e6c1374c7c2fbfa47de5ac5b7869b4f7fb58ce9`; bridge `6b8210ac6c1579c7657f4dba68d5c1687b9cf802`; original engine `f9dadcaf1797cf5ed38f2c1eb50841f37c2d46c7` and original controller `1e06131e7c804fc02c0888af68ed2ba56cbf7e7d`. The class kit includes the complete tracked source, installable skill, raw callbacks/evidence, lifecycle logs, protocols, grades, hashes, tests and preserved earlier failures. The callback bridge needs an external hosted agent; it is not automatic ChatGPT account integration. The offline demo is synthetic.

[Memory bank](memory-bank/README.md) · [Working fork](https://github.com/amipcoaching2027/last30days-skill/tree/feat/adaptive-research) · [Draft PR](https://github.com/amipcoaching2027/last30days-skill/pull/1). No merge or release was performed.

## Operational failure and assessment qualifications

The operational audit passed 20/20 records with zero integrity issues:78 callback attempts,75 successes,48 semantic attempts,30 web callbacks and39 logical web queries. Three 120-second callback timeouts occurred in one candidate run; two late responsefiles stayed unconsumed and the final timed-out extraction had no response. That run retained zero assessable findings. Its lower semantic-call count reflects failure rather than an optimization win. All39 native attempts and108 page attempts remain recorded, including two page failures. Actual hosted search/open operation counts are unobservable; per-query quotas were instructed, while logical query/callback counts were verified.

Additional strict per-case precision checks also fail: a zero-assertion answer has precision=null, not 100%. Aggregateprecision cannot substitute for the per-case requirement. See PROTOCOL-COMPLIANCE.json and GAP-DIAGNOSIS.metadata.json; no grade, old protocol or runtime was amended and no feedback-driven retest occurred.

One assessor explicitly left secondary attached targets unverified while checking factual truth against primary pages. Citation-support values are verified lower bounds with unequal verification breadth across packets. This limits that citation comparison; the frozen counts and original assessor records remain available without reconciliation.

# Reproducible research comparison

Latest bounded comparison: [support/call repair results](research-support-repair-results.md). All 20 current outputs were retained. Candidate recovery was **39/45** versus original **28/45**, but support **110/113**, callbacks **12/12/10**, follow-ups **3/3/2**, **230.0s** mean and fresh **2/5** failed the locked gates. The stricter new eight-call/one-follow-up gates are specific to that phase; prior eleven-call criteria remain unchanged in their own records. Candidate `bb7a5d0` was reverted in `8378d23`; it is archived, not retained or promoted. Restored code passed 14,157 tests at 88.70% coverage. The benchmark below preserves historical phases and the retained bridge interfaces.

The class fork includes `examples/benchmark_adaptive_research.py` for measuring
real public retrieval against immutable upstream commit
`f9dadcaf1797cf5ed38f2c1eb50841f37c2d46c7`. No model downloads are performed.

**Current status: individual judgments remain the default.** The first frozen
batch optimization candidate, local snapshot
`42a343471e38ada278e0b608a3db49ea1931467c`, failed the expected-fact recall gate:
**12/15** compared with **15/15** for its contemporary individual control.
Supported-claim precision was 100% under that rubric, which did not compensate
for missing expected facts. This candidate was not adopted as the default.
The subsequent bounded repair recovered **13/15** development facts and **5/5**
on a new held-out case, again missing the 15/15 preservation gate. Experimental
batch mode remains an explicit opt-in. See the
[full repair results](research-optimization-repair-results.md); neither failed
candidate is described as accuracy-preserving.

The atomic-fact experiment subsequently recovered **13/15** and hit a context
limit on its fresh case. A compact-citation/direct-planning follow-up recovered
**14/15** versus **9/15** for a freshly run original reference, with **5/5** for
both on the new held-out topic. It used **12 semantic callbacks** and **268.3s**
mean regression time, missing the predeclared 11-call/171.8s target. The remaining
accuracy miss omitted PostgreSQL's default method despite available evidence.
See [the compact recovery results](research-compact-results.md) and
[the atomic results](research-atomic-results.md). An interrupted execution and
one separately frozen infrastructure recovery are preserved; they are not pooled.

The December 8 facet-coverage and retrieval-overlap repair completed all 20
executions and independently frozen grades. The joined comparison failed accuracy,
regression support, timing and semantic-call gates. It keeps individual/model/off/serial defaults unchanged. Its new
finite contract allows one runtime candidate, three fixed trials of the three
regression topics in both arms (18 outputs), and one new held-out pair (two
outputs), for 20 selected outcomes. There are no output-based revisions or
unplanned reruns. An infrastructure failure is retained and makes the phase
incomplete rather than automatically starting another phase.

The candidate must recover **15/15 in each trial (45/45 total)**, retain 100%
supported-assertion precision, use **at most 11 semantic callbacks per regression
trial**, and recover **5/5** on the new held-out case. Its median of three summed
regression-controller times must be at most **515,442.487ms**, with at least two
of the three totals below that threshold. Report every trial total and its range;
passing this small set does not establish universal accuracy or latency. Freeze
source, bridge, protocol, helpers, limits and identity mapping before execution;
freeze all 20 independent scores before joining identities and performance.
Keep gold, held-out content and the maintainer memory bank outside runtime
inputs and retrieval. This is a new comparison, preserving every older failure.

The frozen runtime was `6e6c1374c7c2fbfa47de5ac5b7869b4f7fb58ce9` and bridge
`6b8210ac6c1579c7657f4dba68d5c1687b9cf802`. Candidate trial controller totals
were **840,348.234 / 727,104.171 / 750,888.437ms**, with median 750,888.437ms
and zero below threshold. Semantic attempts were **10 / 12 / 12**, so trials 2
and 3 exceeded the call gate. The first lower count came from failed callbacks
and absent later stages, not an optimization win. Mean controller time across
the nine regression executions was **257.6s candidate versus 87.4s original**;
complete process means were 259.3s and 90.4s. Retain this descriptive comparison
under its fixed scheduling policy; it does not isolate direct-provider latency.

Software validation recorded 14,147 passing tests and 88.69% coverage above the
unchanged 81% floor; fixtures and MCP sync passed, with Go unavailable. The
corrected operational audit passed all 20 records, source/context membership
and callback fingerprints, retaining 78 attempts, 75 successes and three timeouts
in one execution. The original audit and auditor-only revision record remain
preserved; no frozen source, answer, metric or score changed. Operational checks
do not establish factual quality or independently authenticate publishers.

Regression payloads were 773,436 UTF-8 bytes candidate versus 194,642 original.
Direct model-provider calls/charges were zero; hosted tokens, subscription/compute,
tool billing and total transport remain unknown. See the
[execution and timing record](memory-bank/20261209_execution-and-timing.md) for
metadata hashes and measured scopes. Candidate recovery was **8/15, 11/15 and
14/15** versus original **9/15, 11/15 and 13/15**, both **33/45** in aggregate.
Candidate support was **120/127 (94.5%)**, with seven contradicted assertions,
versus original **108/113 (95.6%)**. Fresh recovery was candidate **2/5** with
9/9 supported assertions versus original **1/5**. The strict per-case precision
check also failed: zero assessable assertions mean precision null, not 100%.
Two late responses remained unconsumed and the final timed-out extraction had
no response in the empty candidate execution. One assessor left secondary
attached targets unverified while checking factual support from primary pages;
citation counts are unequal-breadth verified lower bounds, with no frozen
regrading. See the [final comparison](research-facet-results.md). The bounded
repair failed, and no further live evaluation or default promotion follows.

Keep that failed recall result separate from the older **12-call budget pilot**:
its cap stopped a schedule that could require 15 semantic callbacks. The later
24-call cap fixed that budget constraint; it did not establish preserved recall.
Preserve both sets of artifacts rather than replacing either failed attempt.

The default command previews the execution manifest without loading provider
configuration, running an engine, or making network calls. Inputs contain only
neutral topics: `{"cases":[{"case_id":"T1","topic":"Investigate SQLite WAL mode for a concurrent application."}]}`.
Answer keys, labels and source lists are rejected. Keep the independent grader's
frozen rubric and expected answers outside runtime inputs and retrieval.

For development, this direct invocation performs credential-free acquisition:

```sh
.venv/bin/python examples/benchmark_adaptive_research.py \
  --topics-json /absolute/path/public-topics.json \
  --output-dir /absolute/path/fresh-results \
  --as-of 2026-12-06 --days 30 \
  --search reddit,hackernews,github,web \
  --max-seconds-per-arm 90 --retrieval-only --execute-live
```

Both arms run the original source engine with identical flags, deterministic
queries, source lanes and date window. The runner extracts tracked Git snapshots
without modifying the checkout. It alternates arm order by topic, records raw
public reports, evidence/context hashes, usage, source failures and elapsed time,
and refuses to overwrite a completed result directory. Parent API credentials,
browser sessions, private corpora and persistence are excluded.
The `web` alias uses the engine's explicit `--web-backend=keyless`, which can
still return throttled or unavailable. Preserve those source failures.

Retrieval-only results measure acquisition and availability. They do not execute
the adaptive controller or measure answer accuracy. Zero model calls means zero
model API charges; missing source usage and network byte totals remain unknown.
The two snapshots share their source engine, so this diagnostic is not evidence
of an improvement in reasoning.

The live model-comparison mode is intentionally blocked until provider access,
prices, input/output token caps and a spending limit can be verified. Specifying
prices alone does not enable it. Its planned baseline is original retrieval plus
one controlled synthesis with the same model, rather than a complete simulation
of every host's original slash-command experience. Report that distinction and
the additional search/model work used by the adaptive arm.

For a classroom exercise, a separate hosted-session bridge can use ChatGPT/Codex
agents as inference callbacks without creating an API key. This exercises the
controller through numbered JSON request/response files. Record the deployment
identifier and token counts as unknown when the host does not expose them.
Report direct model API charges separately from unknown hosted-session compute,
subscription and tool costs. Agent dispatch and file polling contribute to wall
latency; these measurements do not establish direct-provider API performance.
Use a fresh inference agent for each case/arm and prohibit answer-key access.

`examples/benchmark_chatgpt_bridge.py` runs one case and arm. It writes a numbered
`inbox/*.request.json`, then waits for an isolated host agent to write the paired
bare JSON response atomically. This is an agent-orchestrated classroom harness,
not an automatic ChatGPT account integration. Both arms can use the same capped
hosted web fallback (`--host-web-search`) and the same page-read cap. The primary
comparison keeps six keyless page reads in every arm. `--max-page-reads` accepts
0 through 6; changing it is a separate evidence-access experiment and must be
recorded for every arm.
Requests and responses, protocol hashes, raw source packets and final findings
remain available for an independent grader. Set `ADAPTIVE_COMMIT` to the full
40-character, batch-capable snapshot SHA frozen in the execution plan. A direct
invocation looks like:

```sh
.venv/bin/python examples/benchmark_chatgpt_bridge.py \
  --topics-json /absolute/path/public-topics.json --case-id T1 \
  --arm adaptive --commit "$ADAPTIVE_COMMIT" \
  --output-dir /absolute/path/fresh-adaptive-case --host-web-search \
  --judgment-mode batch --max-model-calls 24 --max-page-reads 6
```

For the original arm use `--arm original`, the frozen upstream commit above,
and `--controller-commit "$ADAPTIVE_COMMIT"`. The original
engine stays unchanged; the companion supplies shared formatting and callbacks.
Use `--arm adaptive --judgment-mode individual` with the same adaptive snapshot
for the default per-claim control. Explicit experimental `batch` mode issues at most one
`judge_batch` call per eligible round, returning separate claim-ID-bound typed
verdicts. The bridge requires exactly one judgment for every requested claim;
missing, duplicate, unknown or malformed judgments fail the response without
triggering individual-call retries.

The facet candidate explicitly adds `--coverage-mode facets` and
`--retrieval-mode concurrent` to its batch/direct invocation. Both flags default
to `off` and `serial`; the original arm rejects nondefault experimental settings
before loading inputs. Facet mode requires batch judgments and requests a separate
bounded coverage result for every known question in the same semantic callback.
Coverage validation failure leaves questions unresolved while independently valid
claim verdicts survive. No new semantic stage is introduced. See the
[adaptive contract](adaptive-research.md#optional-requested-facet-coverage).

The development bridge also accepts `--query-policy {legacy,preserve}`. The
default `legacy` policy keeps the existing first-sentence heuristic, removes a
leading “Investigate” and the contextual ` for ...` suffix, and caps search text
at 256 characters. The original arm requires that policy. An adaptive candidate
can explicitly select `--query-policy preserve` to pass the caller's stripped
search text, including its subject, sentences and `for` clauses, through native
and hosted acquisition up to the existing 1,000-character query bound. It applies
to the initial query and follow-ups; native acquisition does not shorten it again.
Ranking text retains the caller's full query. Protocols, metrics and per-query
acquisition events record the selected policy and actual search text. This is a
benchmark option, with no new semantic stage, source access or search quota.
It is not an installed skill/helper flag or a change to historical comparisons.

Concurrent retrieval overlaps native subprocesses and hosted web acquisition.
At most two admitted queries share a `web_search_batch` callback, with code-owned
query IDs required exactly once in the response. Each query retains its two
searches, three opened pages, six evidence rows and 4,000-character excerpt
limits; unused quotas cannot move between IDs. The four-logical-query total,
native 60-second cap, host 120-second cap and arm deadline remain unchanged.
Results merge in input order with native evidence first. Page reads remain
serial. Neither batching nor overlap grants extra source access.

Count `hosted_web_queries` separately from hosted web callbacks: one batched
callback may serve two logical queries. Attempted and failed work remains counted.
Per-query acquisition events share `retrieval_batch_id`,
`hosted_web_callback_id` and timing-scope labels. A `shared_batch` elapsed value
is replicated across its query records; aggregate the callback once or
deduplicate by batch ID. Do not sum shared waiting time twice. Report these
stage measures alongside controller and complete process wall time, which include
host dispatch, file polling and native-worker cleanup.

| Setting | Shared primary comparison value |
|---|---|
| Semantic callback cap | 24 attempts, including failures. |
| Adaptive questions / rounds / searches | 2 / 2 / 4. The original arm performs one search and one extraction. |
| Extraction / evidence / serialized context caps | 6 outer groups, up to 36 batch facts (6 legacy claims) / 40 evidence entries / 24,000 characters per semantic payload. |
| Additional page reads | 6 attempts, at most 15 seconds each, in every arm. |
| Arm / response / engine-search time limits | 600 / 120 / 60 seconds. |
| Public source lanes | Reddit, Hacker News, GitHub and explicit keyless web; the same hosted web fallback is available to every arm. |
| Hosted web access | At most 4 logical public queries, each allowing 2 searches and 3 opened pages; serial mode uses one callback per query, concurrent mode can batch at most 2 queries per callback. Report queries and callbacks separately. |

Both adaptive modes share those limits and the same source configuration. Batch
context must fit all included claims and their cited spans in one allowance;
context pressure does not grant a larger allowance or extra model calls. With
two rounds and six eligible claims, the semantic schedule can require five
calls in batch mode (one plan, two extractions, two batch judgments), compared
with fifteen in individual mode. These are schedule bounds, not live latency or
accuracy measurements. An explicitly smaller cap remains enforced and can
leave findings unassessed; preserve that outcome.

The separate compact-context candidate adds explicit `--planning-mode direct`
for adaptive runs; the harness defaults to `model` and rejects direct planning
for the original arm. Direct mode replaces the planning callback with a
code-owned question containing the unchanged topic and a bounded initial query.
Batch context may losslessly intern repeated exact citation pairs when both
serialized characters and UTF-8 bytes decrease. The protocol records the selected
planning mode and citation encoding; payload measurements count what was sent.
Extraction still returns inline citations, and the same source spans and
24,000-character allowance apply. A soft 6–12-fact prompt target prioritizes a
compact complete answer without reducing the allowed 36 hosted facts or omitting
requested facets. These are protocol changes, not measured improvements.
This candidate's separately frozen eight-output comparison preserves all prior
phases and permits no repeats or post-output tuning.

The earlier three-case hosted adaptive experiment used **31 semantic callbacks
plus 7 hosted web callbacks, 38 total**. That is a historical result from the
individual-judgment implementation. It does not describe the experimental batch mode
or establish an optimization result. Preserve its source artifacts and timing
profile when reporting a later comparison, including earlier attempts that
stopped at a smaller callback cap.

The first frozen optimization comparison used three contemporary arms on each of
three regression topics: original one-pass synthesis, adaptive individual
judgments, and adaptive batch judgments. One fresh held-out topic added original
and adaptive batch arms, for eleven outputs. Keep its frozen topics, rubric,
snapshots, caps, source access, execution order and all raw outputs, including
the failed recall gate above. It is the first evaluation, not the repair result.

The bounded repair phase produced **five new exploratory outputs**, including a
fresh held-out case. The changes preserve explicit gaps for known questions so
they block `coverage_complete`, and provide later extraction with compact prior
supported claims and their cited spans. Latest claims still undergo fresh
attribution and contextual assessment; no prior supported verdict is carried
forward automatically. The stage JSON contracts and configured caps stay the
same. Freeze the repair snapshot, prompts, rubric, cases, order and source policy
before those outputs, and use a fresh isolated hosted agent per run.

Development controls reused from the earlier comparison are noncontemporaneous.
Label them as historical controls, and report dates, source availability and
scheduling differences. They cannot isolate a repair effect from live-source or
host-model variation. A fresh held-out case is required because earlier cases
already informed the repair; do not tune on its answers. If the candidate fails
again, retain the individual default.

Report attempted and successful semantic, web and total hosted callback counts,
per-stage and total latency, measured payload bytes, and unknown hosted token
and cost values. The result is recorded separately above; the frozen execution
plan and all failed outcomes remain unchanged.

For answer evaluation, freeze primary-source expected facts and scoring rules
before viewing outputs. Score eligible factual assertions, expected-fact recall
and citation support separately. Include failed/empty runs, actual usage, measured
latency and unknown costs. Reserve held-out cases for final scoring; preserve
earlier failed attempts and never tune on held-out answers. A small classroom
task set cannot establish general superiority.

The [December 9 query repair report](research-query-repair-results.md) records two exposed developer pilots after query preservation. Both recovered 15/15, but neither met support/call/time gates together; the slower context optimization was reverted. No new original-arm final comparison or held-out case followed.

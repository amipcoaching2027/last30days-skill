# Reproducible research comparison

The class fork includes `examples/benchmark_adaptive_research.py` for measuring
real public retrieval against immutable upstream commit
`f9dadcaf1797cf5ed38f2c1eb50841f37c2d46c7`. No model downloads are performed.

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
for the per-claim control. The default `batch` mode issues at most one
`judge_batch` call per eligible round, returning separate claim-ID-bound typed
verdicts. The bridge requires exactly one judgment for every requested claim;
missing, duplicate, unknown or malformed judgments fail the response without
triggering individual-call retries.

| Setting | Shared primary comparison value |
|---|---|
| Semantic callback cap | 24 attempts, including failures. |
| Adaptive questions / rounds / searches | 2 / 2 / 4. The original arm performs one search and one extraction. |
| Claim / evidence / serialized context caps | 6 claims / 40 evidence entries / 24,000 characters per semantic payload. |
| Additional page reads | 6 attempts, at most 15 seconds each, in every arm. |
| Arm / response / engine-search time limits | 600 / 120 / 60 seconds. |
| Public source lanes | Reddit, Hacker News, GitHub and explicit keyless web; the same hosted web fallback is available to every arm. |
| Hosted web access | At most 4 callbacks, each allowing 2 searches and 3 opened pages; counted separately from semantic callbacks. |

Both adaptive modes share those limits and the same source configuration. Batch
context must fit all included claims and their cited spans in one allowance;
context pressure does not grant a larger allowance or extra model calls. With
two rounds and six eligible claims, the semantic schedule can require five
calls in batch mode (one plan, two extractions, two batch judgments), compared
with fifteen in individual mode. These are schedule bounds, not live latency or
accuracy measurements. An explicitly smaller cap remains enforced and can
leave findings unassessed; preserve that outcome.

The earlier three-case hosted adaptive experiment used **31 semantic callbacks
plus 7 hosted web callbacks, 38 total**. That is a historical result from the
individual-judgment implementation. It does not describe the new batch default
or establish an optimization result. Preserve its source artifacts and timing
profile when reporting a later comparison, including earlier attempts that
stopped at a smaller callback cap.

The planned optimization comparison has three contemporary arms on each of
three regression topics: original one-pass synthesis, adaptive individual
judgments, and adaptive batch judgments. One fresh held-out topic adds original
and adaptive batch arms, for eleven planned outputs. Freeze topics, rubric,
snapshots, caps, source access and execution order before those runs; use a fresh
isolated hosted agent for each arm. Keep all raw outputs, including failures.
Report attempted and successful semantic, web and total hosted callback counts,
per-stage and total latency, measured payload bytes, and unknown hosted token
and cost values. No live result or accuracy improvement is implied by this plan.

For answer evaluation, freeze primary-source expected facts and scoring rules
before viewing outputs. Score eligible factual assertions, expected-fact recall
and citation support separately. Include failed/empty runs, actual usage, measured
latency and unknown costs. Reserve held-out cases for final scoring; preserve
earlier failed attempts and never tune on held-out answers. A small classroom
task set cannot establish general superiority.

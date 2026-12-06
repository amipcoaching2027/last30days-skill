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
hosted web fallback (`--host-web-search`) and six existing keyless page reads.
Requests and responses, protocol hashes, raw source packets and final findings
remain available for an independent grader. A direct invocation looks like:

```sh
.venv/bin/python examples/benchmark_chatgpt_bridge.py \
  --topics-json /absolute/path/public-topics.json --case-id T1 \
  --arm adaptive --commit 673619231334babc045bbfe11507ccb00091a9cd \
  --output-dir /absolute/path/fresh-adaptive-case --host-web-search \
  --max-model-calls 24
```

For the original arm use `--arm original`, the frozen upstream commit above,
and `--controller-commit` pointing to the same current helper commit. The original
engine stays unchanged; the companion supplies shared formatting and callbacks.
The default 24-call cap matches the production helper. Two rounds with six
claims can require 15 semantic calls (one plan, two extractions and 12 judgments).
An explicitly smaller cap remains enforced and can leave findings unassessed;
preserve that outcome instead of silently spending beyond the requested bound.

For answer evaluation, freeze primary-source expected facts and scoring rules
before viewing outputs. Score eligible factual assertions, expected-fact recall
and citation support separately. Include failed/empty runs, actual usage, measured
latency and unknown costs. Reserve held-out cases for final scoring; preserve
earlier failed attempts and never tune on held-out answers. A three-topic class
exercise cannot establish general superiority.

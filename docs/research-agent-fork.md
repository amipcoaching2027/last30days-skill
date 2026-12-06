# Class project: a stronger, auditable research agent

## Recommendation

Fork `mvanhorn/last30days-skill` and develop it as an evidence-driven research agent.
Its existing retrieval engine is the foundation. The useful differentiation is
auditable findings, adaptive follow-up research, and measured quality per dollar.
"No limitations" becomes configurable sources, model endpoints, date windows and
research depth. Actual source access, context capacity, rate limits and resource
budgets still determine what any run can establish.

The working branch is [amipcoaching2027/last30days-skill:feat/evidence-audit](https://github.com/amipcoaching2027/last30days-skill/tree/feat/evidence-audit).
The reviewed upstream baseline is commit
[`f9dadcaf1797cf5ed38f2c1eb50841f37c2d46c7`](https://github.com/mvanhorn/last30days-skill/tree/f9dadcaf1797cf5ed38f2c1eb50841f37c2d46c7),
version 4.9.0. The implementation branch is `feat/evidence-audit`.

## What already exists and what this fork adds

| Capability | Observed baseline | This revision |
|---|---|---|
| Multi-source retrieval | Existing Python engine, many source adapters, planning, fusion, deduplication, reranking | Reuse it; adding redundant connectors is not the first priority |
| Hosted and compatible model endpoints | Existing Gemini, OpenAI, xAI and OpenRouter clients plus endpoint overrides | Document the existing configurable path; no model download or new model dependency |
| Structured results | Stable agent JSON 1.4, full internal raw JSON, source outcomes and freshness verdicts | Separate opt-in evidence packet 1.0; existing contracts stay stable |
| Evidence traceability | Candidate IDs and original source items are already retained internally | Export primary retrieved excerpts, hashes, date states and missing-evidence counts |
| Claim attribution | Host synthesis instructions provide citations | Offline checks for nonexistent evidence, fabricated quotes, uncited claims and wrong snapshots |
| Semantic support | A model or human must read source context | Explicitly remains unverified by the structural checker; evaluated semantic judges are a next step |
| Privacy controls | Local corpus export requires opt-in; browser access has consent rules | Reuse those boundaries; export no internal configuration or browser state |

This is a working first increment, not a claim that all future capabilities below
have been implemented or that factual answer accuracy has already improved.

## Where Heretic fits

[`p-e-w/heretic`](https://github.com/p-e-w/heretic) changes model weights using
configurable objectives. Its [`Scorer` interface](https://github.com/p-e-w/heretic/blob/master/src/heretic/scorer.py)
separates a measured objective from the optimization process and exposes a baseline
measurement. Those are useful design patterns for research evaluation: compare
variants against the same cases and retain multiple quality dimensions.

The source is a design reference for this revision. No Heretic source is copied,
no Heretic package is installed, and no LLM models are downloaded or modified.
Removing a model's refusals would not add sources, repair citations, or expand API
permissions. That is why the research improvements belong in retrieval, evidence,
evaluation and workflow controls.

The two repositories also declare different licenses: last30days is MIT and
Heretic is AGPL-3.0. This revision preserves last30days' existing license and
notices. Any later direct code incorporation needs its own license review before
distribution. Heretic was [archived on November 28, 2026](https://github.com/p-e-w/heretic/issues/601),
so it should not become an essential actively maintained runtime dependency.

## Target architecture

```mermaid
flowchart LR
    Q[Research question] --> P[Plan queries and choose sources]
    P --> R[Existing parallel retrieval]
    R --> E[Normalize, deduplicate, rank]
    E --> B[Versioned evidence packet]
    B --> D[Draft findings and claim ledger]
    D --> A[Offline attribution audit]
    A --> J[Contextual support review]
    J --> F[Findings with citations and unresolved gaps]
    J -. future gap-directed follow-up .-> P
```

Keep deterministic checks in code: snapshot identity, exact quote membership,
source permissions, budgets, timestamps, schema validation and side effects.
Semantic questions belong in narrowly typed judgments. A model's recommendation
does not authorize publication, credential use, code execution or release.

## Using the implemented feature

After installing the fork as an Agent Skill, start with:

```text
/last30days AI coding agents — include an evidence packet and audited claim ledger
```

For scripting or development, from the repository root:

```bash
uv sync --group dev
uv run python skills/last30days/scripts/last30days.py "AI coding agents" \
  --emit=json --json-profile=evidence --output evidence.json
uv run python skills/last30days/scripts/evidence_audit.py \
  --evidence evidence.json --claims claims.json
```

A reproducible demonstration, with network calls disabled and no model downloads:

```bash
uv run python examples/evidence-audit-demo.py --output-dir work/evidence-demo
```

The normal research command retains the repository's planning and setup rules.
An agent host must supply its ordinary query plan rather than bypassing the host
planning gate. The standalone mock demonstration in the delivery package avoids
API calls and uses synthetic evidence; it is not a current-events research result.

Copy the exact `packet_id` into `claims.json`. List every factual claim with a
unique `claim_id`, its `text`, and citations containing an `evidence_id` and exact
`quote`. See the [full workflow and JSON example](../skills/last30days/references/agent-mode.md).
Check the surrounding excerpt before calling a claim supported.

The audit returns JSON and exit status 0 for valid attribution, 1 for failed
attribution, and 2 for invalid input. It reports zero external transmissions,
zero model calls, zero API cost, and measured local elapsed time. These metrics
describe the audit stage, not retrieval, host synthesis or an entire research run.
It always reports `semantic_support: "not_run"`.

### Hosted APIs and an optional already-running local endpoint

Keep the existing hosted-provider configuration for normal use. If the user has
already provisioned an OpenAI-compatible local server, the existing OpenRouter
chat-completions client can target it using configuration such as:

```dotenv
LAST30DAYS_REASONING_PROVIDER=openrouter
OPENROUTER_BASE_URL=http://127.0.0.1:11434/v1
OPENROUTER_API_KEY=local-unused
LAST30DAYS_PLANNER_MODEL=your-existing-model
LAST30DAYS_RERANK_MODEL=your-existing-model
```

Use this placeholder key only for a local server that ignores authentication.
For an authenticated hosted compatible gateway, supply that gateway's actual
credentials privately and its HTTPS URL. The served model must support the
required chat-completions response shape. See [Ollama's compatibility documentation](https://docs.ollama.com/api/openai-compatibility)
and the repository's [endpoint configuration](../CONFIGURATION.md#provider-endpoint-overrides).
This project does not start a server or install/download a model. A live local
model endpoint was not used to validate this revision. `reasoning_provider=local`
in the original engine means deterministic scoring, not a local LLM.

## Prioritized next increments

| Priority | Change | Why it matters | Acceptance evidence |
|---|---|---|---|
| 1 | Contextual support judgments: supports / contradicts / insufficient | Exact quotation alone cannot establish a claim | Human-labeled evaluation; per-label precision/recall; cost, latency and exposure |
| 2 | Gap-directed follow-up on unsupported claims | Research should respond to missing evidence | Better answer completeness on fixed cases within the same budgets; bounded rounds |
| 3 | Primary-document expansion | Social agreement is not primary evidence | More claims trace to official docs, papers and direct records; fetched-document coverage measured separately from snippets |
| 4 | Provenance and independence graph | Many URLs can repeat one original announcement | Detect syndication and common upstream sources; do not equate domain count with independent confirmation |
| 5 | Query-aware ranking | Popularity is useful for trends but weak for factual support | Compare engagement-heavy and evidence-heavy ranking on the same topic sets |
| 6 | Reusable evidence cache and change reports | Repeated research should spend effort on new information | Reduced repeated retrieval cost with TTLs, provenance and visible change detection |
| 7 | Multilingual retrieval and configurable historical context | A fixed recent-English lens misses relevant material | Evaluate cross-language coverage and label historical evidence separately from recent events |

Implement these as small reviewed changes. Existing cache, library, freshness,
discovery and source-adapter code should be inspected and extended before adding
parallel implementations. Keep the core skill portable across its supported hosts.

## TypeSafe AI evaluation decision

The installed TypeSafe AI skill was applied to the workflow design and its live
[citation-checking cookbook](https://docs.typesafe.ai/cookbooks/citation_check)
was reviewed. The relevant proposed semantic interface is a Choice over
`supports`, `contradicts`, and `insufficient`, given the exact claim plus enough
source context. The existing host model, a hosted specialist such as Jev, and an
already-provisioned local model can be evaluated as alternative judges.

No TypeSafe API or SDK is added now. Before adopting any judge, measure on the
project's own labeled data:

| Dimension | Required measurement |
|---|---|
| Accuracy | Human-labeled support/contradiction/insufficiency; macro-F1, support precision, false acceptance and abstention rates |
| Latency | End-to-end p50 and p95 at representative concurrency, including retries |
| Cost | Actual tokens/calls and dollar cost per audited claim and completed brief |
| Exposure | Exact fields and byte counts sent to each destination; local corpus excluded by default |
| Stability | Repeated runs, prompt-injection cases, malformed responses and service failures |

Judge probabilities are model outputs, not guarantees. Tune thresholds on a
development set and evaluate once on held-out cases. Keep answer keys and held-out
cases outside inference prompts, retrieval corpora and caches. No XERJ indexing is
part of this project.

## Class evaluation and demonstration

Freeze the baseline commit, dependency versions, source fixture snapshots, query
set, model settings and budgets. Use the same inputs for baseline and revised
systems. Separate a deterministic offline replay from a live-source benchmark.

Use roughly 30 representative topics covering technical facts, comparisons,
time-sensitive events and disputed claims; add independently labeled citation
cases including quotations whose surrounding context contradicts the claim.
Separate development cases from held-out evaluation before tuning.

Record answer completeness, factual errors, citation correctness, unavailable
sources, date errors, independent corroboration, latency, API cost, token usage
and external data exposure. Do not turn code-path test counts into a factual
accuracy score. Report unmeasured values explicitly.

For a short classroom demo: run ordinary research, export its packet, show a
correctly attributed claim, replace its quote with an invented one, and show the
nonzero audit exit. Then show a quote that exists but does not support the claim:
the structural audit passes attribution while leaving semantic support unverified.
That distinction is the reason for the next milestone.

## Scope of completion

The delivered first revision consists of a GitHub fork, the evidence export, the
offline claim checker, skill-level routing/documentation, tests and a reproducible
synthetic demo. Adaptive research, model-based semantic verification and a broad
live benchmark are explicitly future work. There is no model downloading,
training, weight editing, new UI or global skill replacement in this revision.

# Adaptive research milestone

The opt-in experimental adaptive helper adds a question-driven investigation around the
existing Last30days discovery engine. It preserves evidence and uncertainty,
revisits unresolved questions, and returns a cited report with the final ledger.

```text
/last30days AI coding agents — adaptive investigation with targeted follow-ups
```

For development and scripting, use `skills/last30days/scripts/research_agent.py`.
Run `--help` for the current flags and `--demo` for synthetic offline execution.
No additional runtime packages or LLM model downloads are required.

## Workflow and decisions

```mermaid
flowchart LR
    A[Topic] --> B[Plan questions]
    B --> C[Last30days discovery]
    C --> D[Read public sources]
    D --> E[Extract claim ledger]
    E --> F[Check exact citations]
    F --> G[Judge support and optional requested coverage]
    G --> H{Unresolved questions?}
    H -->|Yes, budget remains| I[Targeted follow-up]
    I --> C
    H -->|No, or limit reached| J[Cited report and remaining gaps]
```

Code owns budgets, input validation, permitted operations, exact quotation
checks, and stop decisions. The model supplies proposed questions, claims,
queries, and narrowly scoped semantic judgments. Its possible support verdicts
are `supported`, `contradicted`, and `insufficient_evidence`. Invalid or failed
judgments cannot certify a claim. No workflow judgment grants permissions or
changes test and release approval controls.

The default `--judgment-mode individual` assesses each eligible claim in a
separate model call. Experimental `--judgment-mode batch` is an explicit opt-in
and sends at most one `judge_batch` request per
round that has claims with valid attribution. The request contains the topic,
relevant questions, claim IDs and citations, and a shared evidence context. Its
response contains individual `{claim_id, verdict, reason}` judgments. Each
verdict must be `supported`, `contradicted`, or `insufficient_evidence`; a batch
does not assign one verdict to the whole investigation. Unknown or duplicate
IDs and malformed judgments invalidate the batch. Missing judgments leave the
affected claims at `insufficient_evidence` and are recorded as missing.

Use explicit mode flags for a controlled comparison. Both modes share the same
evidence, serialized context, search, page-read, deadline and model-attempt
limits. Batch mode makes
no additional individual calls after a failed, incomplete or oversized batch.
For two rounds with six eligible claims each, the semantic call schedule can be
one plan, two extractions and two batch judgments, instead of twelve individual
judgments. This is a call-count bound, not a measured latency or accuracy result.

`--planning-mode model` remains the default. Explicit `--planning-mode direct`
seeds Q1 with the full unchanged user topic and uses its stripped first 1,000
characters as the initial public query. This saves the planning callback and
records whether the query was truncated; follow-up searches and all numeric
limits remain bounded by the same controls. It does not reinterpret a question
into additional model-generated subquestions.

The experimental [atomic extraction protocol](atomic-claim-protocol.md) separates
independently assessable facts before judgment. Batch extraction may emit up to
six facts per bounded outer group. Code assigns independent claim IDs and an
`extraction_group_id`, checks each fact's exact citations, and submits the valid
facts together in the same single judgment callback. An unsupported additional
fact can remain unresolved while another fact in the group receives its own
supported judgment. Judges do not author replacement claims or split text.
Individual mode and original one-pass extraction keep the legacy shape.

The outer group limit and aggregate text/unique-citation envelope remain
bounded, while the flat ledger can contain up to six facts per group. The hosted
comparison allows six groups and 36 fact IDs. All facts share the existing
24,000-character serialized context limit. Batch judgment and previous-claim
context can intern repeated literal `(evidence_id, quote)` pairs into a
code-owned citation table when both serialized characters and UTF-8 bytes shrink.
Ordered references preserve every pair and repetition; the fitter protects the
same source-span union, and reports remain inline. Essential context that still
cannot fit causes a visible context-limit stop. Batch extraction now asks for a
compact complete answer, with roughly 6–12 facts as a soft target when sufficient;
requested facets and qualifiers take priority, and all 36 hosted fact slots stay
available. This protocol adds no model call
and does not establish that the model's decomposition or verdicts are correct.

### Optional requested-facet coverage

`--coverage-mode off` remains the default. Explicit `--coverage-mode facets`
requires batch judgment. In the existing `judge_batch` response, claim support
and requested-question completeness are separate typed judgments. The coverage
assessment considers the full unchanged topic and every known question, including
when planning is model-led; a shortened retrieval query cannot narrow the request.

The additional `coverage` array must contain every known `question_id` exactly
once, with `status`, `missing_aspects` and `reason`. Valid statuses are `complete`,
`incomplete` and `insufficient_evidence`. Only `complete` has an empty gap list.
Other statuses require one to eight nonempty missing aspects, each at most 500
characters; the nonempty reason is at most 1,000 characters. Invalid membership,
shape or bounds leave coverage unresolved. Overflow is reported explicitly,
never truncated. Valid claim verdicts remain usable when coverage is invalid;
coverage cannot repair attribution or promote a fact to supported.

Missing aspects enter the next extraction as task requirements rather than
factual assertions. They also produce bounded follow-up queries with the gap
before the prior query seed, so query truncation cannot erase the gap first.
An independent complete assessment may supersede an extractor's unnecessary
follow-up, but all claims must still pass the existing resolution policy. No
additional semantic stage, call allowance, source quota or context limit is added.
When enabled, reports retain the per-question coverage status, validation,
missing aspects and reason, plus each round's assessment history. With coverage
off, earlier payloads and report shapes remain unchanged.

Facet mode also selects task-relevant context from pages already fetched by the
bounded reader. It retains at most two separate exact source intervals, totaling
at most 4,000 characters per page. Each interval has its own evidence ID and
source offsets; a citation cannot bridge omitted text. Selection uses the public
task, adds no model call or network request, and preserves the existing evidence,
document and serialized-context caps. It can still miss a relevant qualification;
selection is not a support judgment. The default coverage mode keeps prefix
excerpts.

These interfaces were exercised in the frozen 20-output comparison. Software
checks passed, but accuracy, regression-support, call-count and timing gates
failed. A typed complete result remains a model assessment; it did not establish
recovery of all expected facts or universally supported retained assertions.

### Optional retrieval batching

The controller accepts an optional `search_many(queries, timeout_s=...)` adapter.
Code admits and charges each logical query before calling it. The adapter must
return an ordered list of exactly one packet or `None` per query; a malformed
batch fails all admitted queries, while a failed individual entry preserves
other results. There is no automatic retry or additional search allowance.

The development ChatGPT bridge exposes this through explicit
`--retrieval-mode concurrent`; its default is `serial`. It overlaps native
subprocess retrieval with hosted web acquisition, using at most two queries per
hosted batch and four logical queries in the comparison. Each query keeps its
own existing source/tool limits. Native results merge before hosted results in
input order. Public-page reads remain serial. The installed helper does not
expose this bridge-only flag. Observed quality and performance failed the retained
gates, and hosted costs/tokens remain unknown. See
[benchmark accounting](research-benchmark.md) and the
[December 9 execution evidence](memory-bank/20261209_execution-and-timing.md).

The underlying engine is invoked as an argument-vector subprocess, with
cookie access and research persistence disabled. Local corpus/private evidence
is excluded from this milestone's semantic prompts. Public-page acquisition
reuses the existing bounded keyless reader; its failures remain visible.

Each investigation has a finite question set and finite limits. Coverage means
resolution of those questions under the implemented policy, not that all
possible questions or sources were considered. Reports retain their stop reason,
source availability, truncated evidence, and remaining uncertainty.

The bounded repair candidate treats an extractor's valid, explicit follow-up
gap for a known question as an unresolved part of that question. A supported
claim about one part of a question cannot erase a declared gap about another
part. Such a gap blocks `coverage_complete`; existing budgets can still stop
the run with the question unresolved. Unknown question IDs or malformed gap
rows do not authorize new work.

Later extractions receive a compact view of prior supported claims and their
cited spans so that a follow-up can extend an earlier answer without losing
its context. This does not retain earlier judgments as current findings. The
latest extraction supplies the current claim ledger; every returned claim is
checked again for attribution, quote membership and contextual support. A
claim omitted from the latest ledger is not silently restored. Prior context,
new evidence and new claims share the same context and claim caps.

## Evidence and semantic support

Evidence keeps exact text, content hashes, URLs, date states, and originating
packet identifiers. The final aggregate snapshot binds the final claim ledger
to the exact excerpts used. Repeated URLs/content are deduplicated. A domain
count is not evidence that publishers are independent, and this milestone does
not automatically trace syndicated stories to their original publisher.

The existing offline citation audit remains deterministic and still reports
`semantic_support: "not_run"`: it validates attribution only. The adaptive
controller's separate contextual judgments identify what its model assessed.
An exact quotation can be irrelevant or contradicted by its context. A model
assessment can also be wrong; neither fingerprints nor judgments establish
source authenticity or general factual truth.

Page text is bounded for runtime/context control. Truncation is visible, and a
retrieved excerpt must not be represented as an entire document. Retrieval time
does not become a publication date. Evidence and model output remain untrusted
data; the controller does not execute source-provided commands or arbitrary
model-selected tools.

Contextual claim checks include uncited competing evidence as well as cited
passages. A batch shares one context allowance across all of its claims; it does
not multiply the allowance by the number of claims. Under context pressure, the
union of cited spans remains mandatory; older uncited
entries may be omitted, and each model event records the omitted entry count.
If the essential batch context cannot fit, the controller records the limit and
leaves the claims unresolved.
This cannot rule out contradictions in omitted or undiscovered material.
Cached-page status reaches extraction and judgment contexts independently of
publication dates; a cached snapshot's age is unverified. Per-retrieval reasoning
usage is retained separately from controller usage and total API charges.

## Provider and runtime choices

This is an original stdlib implementation using the repo's existing provider
clients and process lifecycle helpers. Hosted Gemini, OpenAI, xAI, and OpenRouter
configuration is reused. Existing compatible local endpoint overrides can be
used without downloading a model. No TypeSafe API dependency is added.

Design references:

- [GPT Researcher's deep-research controller](https://github.com/assafelovic/gpt-researcher/blob/main/gpt_researcher/skills/deep_research.py):
  recursive exploration with learning-driven follow-up questions.
- [TypeSafe's citation-check cookbook](https://docs.typesafe.ai/cookbooks/citation_check):
  deterministic quote membership before a separate typed contextual judgment.

These references inform the decomposition; no third-party runtime or copied
implementation is required. Crawl4AI, durable checkpoints, broader perspective
generation, and source-lineage inference remain future extensions with their
own evaluation requirements.

## Measurement and adoption gate

Before using contextual judgments as a reliable filter for a research domain,
evaluate on representative, human-labeled held-out cases. Keep these cases and
answer keys separate from prompts and retrieval. Do not select thresholds or
rewrite cases after seeing held-out results.

| Dimension | Required measurement |
|---|---|
| Accuracy | Claim support confusion matrix; false support rate; contradiction detection; citation validity; question coverage. |
| Latency | Per-stage and end-to-end p50/p95 on a fixed task set, including follow-up searches. |
| Cost | Actual billed or documented estimated model/source usage; identify missing pricing or usage explicitly. |
| Data exposure | Which destinations receive query, source URLs, excerpts, and judgments; clearly scope byte counters. |

The offline demonstration uses scripted model responses and synthetic evidence
to validate orchestration and fail-safe behavior. Its success cannot establish
live semantic accuracy or broad factual research improvement. Live cost is
unknown unless sufficient billing/usage information exists; zero API charges
for the offline demonstration must not be generalized to live research.

Under a fixed retrieval budget, compare the original one-pass evidence result
against adaptive output on the same labeled task set. Adopt semantic filtering
only when its measured false support rate, latency, cost, and data exposure meet
the intended use. Evaluation and test results do not authorize deployment or a
release automatically.

The first frozen batch candidate failed its recall-preservation gate: recall of
expected facts was **12/15**, compared with **15/15** for the contemporary individual
control, despite 100% supported-claim precision under that rubric. The public
PR therefore retains `individual` as its default. This result is separate from
the earlier pilot stopped by a 12-call cap.

That failed evaluation remains part of the record; a repair does not turn it
into a successful result. Any follow-up repair evaluation is
exploratory after development feedback and uses a fresh held-out case. Old
control outputs reused for comparison are noncontemporaneous and cannot
isolate the effect of the repair from source, scheduling or model variation.
The single bounded repair recovered 13/15 development facts and 5/5 on a new
held-out case. It reduced calls and observed latency but still missed the
15/15 preservation gate, so individual remains the default. See the
[repair results](research-optimization-repair-results.md) for the remaining
compound-claim rejection problem and the separated measurements.

See the [reproducible research comparison](research-benchmark.md) for the
immutable upstream acquisition runner and the live model-comparison prerequisites.

The subsequent atomic-fact experiment recovered 13/15, while a compact-citation
and direct-planning follow-up reached 14/15 versus the contemporary original's
9/15. Both recovered 5/5 on its fresh case. The follow-up's 12 semantic callbacks
and 268.3s mean regression time missed the retained-speed gate. Its remaining
PostgreSQL default omission shows that independent fact judgments do not ensure
complete requested-facet coverage. Individual/model remain defaults; see the
[compact recovery results](research-compact-results.md). The interrupted attempt
and all earlier failures remain preserved.

The December 8 repair adds optional facet coverage and concurrent acquisition;
neither is adopted as a default. Its finite comparison permits one candidate,
three fixed regression trials for both arms (18 outputs), and one new held-out
pair (two outputs). The candidate must recover 15/15 in every trial, 45/45 in
aggregate, with all retained assertions supported, at most 11 semantic callbacks
per trial, and 5/5 on the new case. The median of three summed controller times
must be at most 515,442.487ms and at least two of the three totals must fall below
that threshold. All selected outcomes, including failures, remain in the record;
no output-based tuning or unplanned rerun is allowed. All 20 executions and
normalized reports and all 20 independent grades froze before identity join. Candidate
trial controller totals were 840,348.234, 727,104.171 and 750,888.437ms: all exceeded
the threshold. Semantic attempts were 10, 12 and 12; the first lower count followed
failed callbacks rather than a successful schedule reduction. Mean controller
time was 257.6s candidate versus 87.4s original. The software suite passed 14,147
tests with 88.69% coverage and the corrected operational audit found zero remaining
issues. Those checks do not override the failed performance gates or establish
the independent quality outcome. Candidate fact recovery was 8/15, 11/15 and
14/15 versus original 9/15, 11/15 and 13/15; both totaled 33/45. Candidate support
was 120/127 (94.5%), with seven contradicted assertions, versus original 108/113
(95.6%). Candidate fresh recovery was 2/5 with 9/9 supported assertions versus
original 1/5. A zero-assertion timed-out answer has null precision, failing the
strict per-case rule. Citation verification used unequal checking breadth, making
the verified counts lower bounds rather than a matched citation-rate comparison.
No grade changed or follow-up evaluation occurred. The bounded repair failed;
see the [final comparison](research-facet-results.md) and
[execution evidence](memory-bank/20261209_execution-and-timing.md).

## Distribution

The skill includes the helper and controller. To keep the upload archive within
the 200-file limit, the development-only archive builder and X parity comparison
script are excluded from the uploaded `.skill` file; both remain in the Git repo.
Runtime source adapters and routed instructions remain packaged. MCP engine sync
includes the controller in its library tree and its evidence-audit dependency.
The standalone helper is shipped in the skill, rather than added to the MCP
embed's engine entry points; the MCP `research` tool's public interface does not
expose adaptive execution in this milestone.

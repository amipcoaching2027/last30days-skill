# Bounded research optimization repair

The initial batch candidate **failed the accuracy gate**, recovering **12/15 regression facts versus 15/15** for individual judging. That frozen eleven-output experiment remains intact in the initial evaluation, including its scores, failures, raw sources and prior candidate package.

The separate single repair candidate recovered **13/15 regression facts** and **5/5 on a new held-out case**. Supported assertions were **73/73** and **46/46**, respectively. It used **11 versus 31 semantic callbacks** on the same three regression topics (**64.5% fewer**), with mean observed time **171.8 versus 295.6 seconds** (**41.9% less**). The fixed earlier controls are noncontemporaneous references; this does not isolate the causal effect of batching from planning, context retention, stopping rules or source variation.

Frozen repair gates: **not all passed**. Individual judging remains the default; use explicit `--judgment-mode batch` for the experimental optimized path. This small classroom evaluation does not establish general accuracy or production readiness.

## Three-topic regression comparison

| Measurement | Earlier original one-pass | Earlier individual | Failed first batch | Repaired batch |
|---|---:|---:|---:|---:|
| Expected facts recovered | 10/15 | 15/15 | 12/15 | 13/15 |
| Source-supported assertions | 29/29 | 68/68 | 54/54 | 73/73 |
| Verified attached citations | 29/29 | 68/68 | 54/54 | 72/73 |
| Semantic callbacks | 3 | 31 | 11 | 11 |
| Hosted web callbacks | 3 | 7 | 7 | 4 |
| Total hosted callbacks | 6 | 38 | 18 | 15 |
| Serialized payload bytes | 64,237 | 650,934 | 186,835 | 181,064 |
| Mean wall seconds | 74.5 | 295.6 | 230.8 | 171.8 |

Compared with the fixed individual reference, total hosted callbacks fell 60.5% and serialized payload bytes fell 72.2%. Research-arm counts exclude evaluator/developer work. A hosted web callback can perform several search/open tool operations; it is not one network request. The original one-pass reference remained faster and recovered fewer expected facts on these cases.

## New held-out pair

Investigate Kubernetes 1.35 container health probes for a developer deploying a slow-starting service. Explain probe roles and failure actions, startup coordination, configuration defaults, and transport-specific constraints. Use authoritative sources and distinguish configurable behavior from guarantees.

| Measurement | Original one-pass | Repaired batch |
|---|---:|---:|
| Expected facts recovered | 2/5 | 5/5 |
| Source-supported assertions | 6/6 | 46/46 |
| Verified attached citations | 6/6 | 46/46 |
| Semantic / hosted web callbacks | 1 / 1 | 5 / 3 |
| Wall seconds | 101.3 | 329.1 |

The previous Redis held-out case was excluded from repair tuning and validation. No new case was rerun or selected after seeing its output. All five repair score records and normalized hashes froze before identities were joined. The three development arms are inferable from the fixed matrix; only the new held-out pair was label-opaque. A separate agent authored the frozen facts and verified primary sources, but this is agent-assisted review rather than an external human audit. Fact support and attached-citation availability are separate measures; see assertion-level scoring for qualifications.

## Repairs and call reduction

1. Batch each round's contextual checks into one callback with a separate typed verdict and reason per claim ID. Exact attribution and budgets remain controlled by code; missing/invalid judgments remain unresolved and never trigger an automatic per-claim fan-out.
2. Honor valid extractor-declared gaps before marking a question complete. The failed first candidate had explicitly requested follow-ups that the controller ignored because its emitted subset was supported.
3. Preserve compact prior supported claims and their cited spans during later extraction fitting. Previously, dropping those claims and clipping their source passage let a replacement answer lose established coverage. The current answer still needs fresh extraction, attribution and contextual assessment; support is not silently carried forward. Essential context overflow fails closed.
4. Prefer one cohesive planning question when facets share a technology/document set. Cover the requested scope, retain prior supported facts unless corrected, and provide concrete verification when requested and present in the sources. Follow-ups address required gaps rather than expanding research scope.

No model-response schema, numeric cap, provider dependency, credential access or model download was added. The same maxima remain: two questions, two rounds, four searches, six current claims, 24,000 characters per semantic payload, six page-read attempts, 24 semantic attempts and a 600-second arm deadline. Public-source restrictions, exact source quotation, actual extraction-context membership, deadlines and side effects remain independent code controls.

## Remaining accuracy gap

The two missing PostgreSQL facts were present in round-one supported claims and reappeared in round-two extraction. The final judge marked their entire compound claims insufficient because additional clauses lacked unambiguous parameter context or explicit build-system labels. The supported-only report therefore excluded the whole claims, including the expected core facts. This is more specific than simple context loss: preserving source spans did not prevent an uncertain extra clause from suppressing other supported facts in the same claim.

A next design would need atomic claim retention and assessment so each supported fact survives independently of uncertain additions. That design has not been implemented or validated here. The frozen repair protocol allowed one candidate and no output-based repeats; no further quality hunting or held-out tuning was performed. The no-accuracy-loss objective remains unresolved, and batch was not promoted.

## Scope, cost and reproducibility

The original engine is pinned to `f9dadcaf1797cf5ed38f2c1eb50841f37c2d46c7`. The repair runtime is `af40732bc02e18862f0356e570f61841f8cacc56`; its bridge is `0437cb34442f903f6352f2f8f698433cae2200bf`. Earlier controls use runtime `42a343471e38ada278e0b608a3db49ea1931467c`. They are explicitly earlier observations, not a fresh randomized paired trial. The original baseline is unchanged engine retrieval plus one controlled ChatGPT extraction, not every original slash-command host.

All cases used fresh hosted ChatGPT/Codex agent contexts without model overrides. Exact deployment ID, tokens, total host context and hosted billing were not exposed. Stage history remained in each case agent. Filesystem access boundaries were instructed rather than hardened per-agent sandboxes. Semantic callbacks used supplied evidence only; bounded hosted web discovery was available to every arm. Public background documentation may have old or unknown dates. Native source failures and page timeouts remain visible; requested source lanes do not establish actual coverage. Source observations have hashes but are not independently authenticated snapshots.

No paid/model-provider API was called: direct model API charges are recorded as $0 from execution mode and usage metadata, without an independent billing ledger. Hosted subscription, compute, tool costs and tokens remain unknown. Lower call counts and payload bytes are cost proxies, not a dollar-cost efficiency claim. Payload bytes exclude prompt wrappers, retained history, tool traffic and transport overhead. Wall times include live-source variability, shared hosted scheduling, file orchestration and concurrent verification. They are descriptive measurements; no repeated seeds, latency confidence interval or isolated provider benchmark was run.

The original frozen eleven-output comparison and separate five-output repair are preserved independently. No frozen fact or scoring rule was changed. Keys are included after evaluation for audit and are now exposed; these cases must not be called fresh held-out cases again. `MEASUREMENTS.json`, `SCORING.json`, `SCORING.md`, protocols, opaque answers, all raw requests/responses/source packets, source snapshots, logs, code and checksums accompany the class kit.

Final software verification: **13,981 passed, 45 skipped, 339 passing subtests; 88.65% coverage**. The installable skill contains exactly 200 files matching committed runtime bytes. MCP source sync succeeded; Go/race tests were unavailable because no Go compiler is on PATH. No new TypeSafe API dependency was introduced.

[Working feature branch](https://github.com/amipcoaching2027/last30days-skill/tree/feat/adaptive-research) · [Draft PR](https://github.com/amipcoaching2027/last30days-skill/pull/1). No release or upstream merge was performed.

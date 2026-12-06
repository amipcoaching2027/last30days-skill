# Initial batch candidate: failed completeness gate

On the three matched regression topics, batched judgments used **11 semantic callbacks versus 31**, a **64.5% reduction**. Mean observed time fell from **295.6 to 230.8 seconds** per topic (**21.9%**). Batch expected-fact recall was **12/15**, with **54/54** source-supported factual assertions. The fresh held-out batch answer recovered **5/5** facts with **34/34** supported assertions.

The candidate did not pass the frozen adoption checks. This is a four-topic classroom result, with one observation per arm/case; it does not establish general accuracy or provider performance.

## Contemporary comparison on three regression topics

| Measurement | Original engine + one ChatGPT pass | Adaptive individual | Adaptive batch |
|---|---:|---:|---:|
| Expected facts recovered | 10/15 | 15/15 | 12/15 |
| Source-supported assertions | 29/29 | 68/68 | 54/54 |
| Verified attached citation support | 29/29 | 68/68 | 54/54 |
| Semantic callbacks | 3 | 31 | 11 |
| Hosted web callbacks | 3 | 7 | 7 |
| Total hosted callbacks | 6 | 38 | 18 |
| Serialized callback payload bytes | 64,237 | 650,934 | 186,835 |
| Mean arm wall seconds | 74.5 | 295.6 | 230.8 |
| Sum of arm wall seconds | 223.6 | 886.7 | 692.3 |
| Direct model API calls / charges | 0 / $0 | 0 / $0 | 0 / $0 |
| Hosted subscription / inference / tool costs and tokens | Unknown | Unknown | Unknown |

Batch reduced total hosted callbacks by 52.6% and serialized payload bytes by 71.3%. Individual judgment stages consumed 366.8 seconds, versus 95.5 seconds for batch judgments. Planning, retrieval and extraction still consume time; one batch case needed a second research round. The original one-pass baseline remained faster than either adaptive mode.

## Fresh held-out comparison

| Redis Open Source persistence | Original one-pass | Adaptive batch |
|---|---:|---:|
| Expected facts recovered | 4/5 | 5/5 |
| Source-supported assertions | 17/17 | 34/34 |
| Verified attached citation support | 2/17 | 26/34 |
| Semantic / hosted web callbacks | 1 / 1 | 3 / 2 |
| Arm wall seconds | 121.7 | 196.0 |

All four-topic original and batch totals appear in `MEASUREMENTS.json`. The earlier 31-call experiment is preserved separately; the primary efficiency comparison above uses new contemporary individual and batch runs. No benchmark repair or selection rerun occurred.

## What changed

With explicit `--judgment-mode batch`, the candidate sends all structurally eligible current claims in one `judge_batch` callback per round. Each claim receives its own claim-ID-bound verdict and reason. Exact quotation, membership in the actual extraction context, public-source restrictions, deadlines, budgets and side effects remain code-controlled. Missing judgments remain unresolved. Malformed, duplicate or unknown IDs cannot promote claims; no automatic per-claim fallback multiplies calls. The context fitter protects the cited spans for every claim and offers uncited competing evidence within the same context cap. Essential context overflow fails closed. `--judgment-mode individual` retains the older explicit control.

Batch context shares one allowance across all claims and may retain less competing context than separate individual requests. The measured accuracy result applies to this frozen test set; typed judgments and exact quotes are not proof of real-world truth.

## Protocol and measurement limits

A separate agent froze 20 primary-source facts and scoring rules before outputs. CPython 3.14 free threading, SQLite WAL and PostgreSQL 18 asynchronous I/O were exposed regression topics; Redis persistence was fresh held out. Fresh hosted ChatGPT/Codex agent contexts were used per arm/case, with no model override, answer-key access, model-provider API or model download. Exact deployment ID and tokens were not exposed. Each agent retained its stage history and followed an instructed filesystem boundary; these were not independent hardened filesystem sandboxes.

All eleven runs used the same configured 24-call cap, two-question/two-round adaptive limits, six-claim and 24,000-character semantic payload caps, 600-second arm deadline, 120-second callback limit, up to six additional keyless page reads and the same capped hosted web fallback. The original algorithm used one retrieval and one extraction. Public retrieval requested Reddit, Hacker News, GitHub and web with a 30-day window as of 2026-12-06. Actual native source failures persisted, and GitHub did not appear in the captured native source-status maps. Authoritative background documentation was available through hosted web discovery and may have older or unknown publication dates. Observed source text and page snapshots are retained with hashes, without claiming independent authentication.

The unchanged original retrieval engine was pinned to `f9dadcaf1797cf5ed38f2c1eb50841f37c2d46c7`. Both adaptive modes and the shared companion runtime were pinned to `42a343471e38ada278e0b608a3db49ea1931467c`; the bridge was pinned at `c74283ff7c6585dd32bf62697935a1e37cc4024e`. This controlled original baseline does not reproduce every original slash-command host experience.

Wall time includes live-source variation, overlapping hosted scheduling, retained stage history, file orchestration and concurrent verification. Per-arm times are summed for comparison and are not total project elapsed time. Callback counts include failed attempts, although all hosted callbacks succeeded here. A hosted web callback may issue multiple search/open tool operations. Payload bytes measure serialized callback inputs, excluding trusted prompt wrappers, retained host context, tool traffic and transport overhead. Lower payload bytes do not establish total data exposure or monetary savings. No direct model API was called; direct charges are recorded as zero from execution mode and usage metadata, without an independent billing ledger.

Normalized final answers retained exact assertion text and citation targets in an identical bullet format, with opaque random IDs. A separate agent verified primary-source facts and attached citations under frozen rules. All eleven records and normalized hashes froze before identities were joined. The coordinator supplied raw hashes and independently checked the normalization; the grader did not read raw runs. A proposed staged identity join was retracted before any score sharing, preserving the all-eleven blinding rule. Labels were hidden, but writing style can still reveal likely arms; this is agent-assisted review, not an external human audit. Fact support and verified attached-citation support are reported separately; unavailable or unreadable citation URLs remain visible in `SCORING.md`.

## Evidence and delivery

The class kit includes `MEASUREMENTS.json`, `SCORING.json`, `SCORING.md`, frozen protocols and keys, opaque answers, all eleven raw runs, the operational measurement audit, software logs, source archive, installable 200-file skill and checksums. `VALIDATION.md` records 13,955 passed tests, 45 skips, 339 passing subtests and 88.64% coverage after rebuilding a stale archive. The earlier failed archive run and focused command-selection errors are preserved. MCP source sync succeeded; Go/race tests were unavailable because no Go compiler is on PATH.

[Working feature branch](https://github.com/amipcoaching2027/last30days-skill/tree/feat/adaptive-research) · [Draft PR](https://github.com/amipcoaching2027/last30days-skill/pull/1). No release or upstream merge was performed.

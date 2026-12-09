# Query repair developer results — December 9, 2026

The combined target remains unmet. A balanced team diagnosed query corruption,
implemented a generic fix, independently graded two fixed developer pilots and
reverted an unsuccessful optimization. Neither pilot qualified for the final
comparison; no new original-arm run or fresh held-out case was performed.

| Developer candidate | Facts | Supported assertions | Semantic calls | Mean controller time |
| --- | --- | --- | --- | --- |
| Query preservation (`fe991a0`) | 15/15 | 53/54 | 10 | 200.6s |
| Page-window experiment (`1959f4d`) | 15/15 | 59/59 | 12 | 243.5s |

Each row contains one execution of each of three exposed topics. Their total
controller times were 601,665.955ms and 730,425.158ms, both above 515,442.487ms.
The first failed per-case full support because one additional assertion omitted
material source scope. The second passed factual support but exceeded the
11-call ceiling. Both recovered the five expected facts in every case. These
developer observations are not three repeated trials or held-out evidence.

The retained `--query-policy preserve` option in the **development benchmark
bridge** preserves caller search text up to 1,000 characters in native and
hosted acquisition. It fixes the old first-sentence/` for ` transformation that
deleted subjects from constructed follow-ups. Default and original-arm behavior
stay `legacy`. The installed skill helper has no new flag. No model stage,
provider dependency or source quota was added.

The page-window experiment kept exact separate source intervals within existing
caps. Review caught malformed/dense-input computation and the 200-file package
limit; synthetic tests and the full suite verified their fixes. Its live result
still missed the combined gates, so commit `5447dcd` reverted it. Rejected source,
all six raw runs, normalized answers, frozen grades, audit records and software
failures remain retained. It is not promoted as a performance improvement.

Retained code: **14,157 passed, 45 skipped, 339 passing subtests, 88.70% coverage**
above the unchanged 81% floor. Fixture checks: 18 passed, one skipped. MCP sync
and the 200-file package build passed. Go was unavailable and was not installed.
The rejected candidate separately passed 14,190 tests; software validity did
not establish a successful research workflow.

The execution audit verified 33 accepted callbacks (22 semantic, 11 hosted web),
15 logical web queries, 36 page attempts, 524,618 payload UTF-8 bytes and 106,382
response bytes. All 48 protected historical files remained unchanged. Both
pilots used hosted ChatGPT/Codex and credential-free public retrieval. Direct
model-provider calls/charges were zero; no model was downloaded. Tokens, exact
hosted model identity and total subscription/tool cost remain unknown. Read
boundaries and web quotas were instructions, not OS-enforced agent sandboxes.

The independent specialist froze each pilot's three grades before numerical
gate joining. This was open developer assessment, not blinded external grading.
Every attached primary/secondary target was attempted consistently; verified
attached support was 50/54 and 57/59. Unreadable targets were not credited.

The earlier [original comparison](research-facet-results.md) stays unchanged:
original 33/45 facts with 87.4s mean, prior candidate 33/45 with 257.6s mean.
Those historical results are not contemporary controls for these new pilots.
The compact 14/15 phase and all other failures also remain separate.

See the [engineering record](memory-bank/20261209_query-repair.md),
[query failure solution](solutions/integration-issues/constructed-research-queries-lost-subject-2026-12-09.md),
and [benchmark configuration](research-benchmark.md). Raw evidence resolves from
workspace-relative `work/success-repair/`; the class package is
`outputs/last30days-query-repair-class-kit.zip`. Final publication and artifact
hashes are recorded after the source commit in the dynamic external ledger
`outputs/QUERY-REPAIR-PUBLICATION.json`; those paths are pointers, not build
claims at this revision. No release, merge or default promotion occurred.

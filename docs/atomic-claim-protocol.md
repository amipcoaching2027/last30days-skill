# Experimental atomic extraction protocol

Individual judgments remain the default. Explicit batch mode selects grouped
extraction through code-owned `judgment_mode` metadata. Text in a research topic
or source cannot select the protocol. Original one-pass extraction and
individual mode retain the existing `{question_id, text, citations}` shape.

Batch extraction accepts the following group shape alongside legacy claims:

```json
{
  "claims": [
    {
      "question_id": "Q1",
      "facts": [
        {
          "text": "One independently assessable assertion with its qualifications.",
          "citations": [{"evidence_id": "E0001", "quote": "A concise exact source passage"}]
        }
      ]
    }
  ],
  "follow_up_queries": []
}
```

Each group has one known question ID, one to six facts, and at most 2,000 raw
fact-text characters in total. Each fact has its own nonempty text and exact
citations. Keep a clear subject and preserve version, default, negation, scope
and condition qualifiers; model decomposition must not broaden the source.
The hosted validator retains its existing four-citation limit per fact and
allows at most four distinct literal `(evidence_id, quote)` pairs per group.
The controller library retains its existing eight-citation envelope. These
limits bound structure and text, not the truth or atomicity of an assertion.
The trusted batch prompt asks for a compact complete answer to the requested
facets before extra background. Roughly 6–12 facts is a soft target when enough;
the model must retain requested facets and necessary qualifiers rather than
meet that target. All 36 hosted fact slots remain valid. No code truncation or
support criterion changes with this prompt guidance.

Code validates the complete group shape and assigns `extraction_group_id` and
independent claim IDs before judgment. A malformed group is rejected as a
group. Within a valid group, each fact's citations and extraction-context quote
membership are checked independently. An invalidly cited or unsupported member
cannot inherit support from another member. The hosted bridge rejects a
malformed extraction response rather than partially accepting it.

`judge_batch` keeps its existing response contract:

```json
{"judgments":[{"claim_id":"C0001","verdict":"insufficient_evidence","reason":"..."}]}
```

Every requested ID needs its own typed verdict and reason. The judge cannot
invent IDs, rewrite claims or return newly authored subclaims. The hosted bridge
requires complete, unique ID coverage and accepts at most 36 requested fact IDs.
No additional extraction, judgment, retry or fallback call is introduced.

`ResearchLimits.max_claims` limits outer extraction groups; the flat ledger can
contain at most six times that many facts. The hosted comparison's six groups
can therefore yield up to 36 facts, within the previous aggregate text and
distinct-citation envelope. The protocol manifest records both group and fact
limits. The 24,000-character payload, response-byte, deadline and callback caps
stay unchanged. The compact candidate can represent exact repeated citations
losslessly in batch judgment or later batch extraction's previous-claim context:

```json
{
  "claims": [{"claim_id":"C0001","text":"An assertion","citation_refs":["R0001","R0001"]}],
  "citation_table": [{"citation_id":"R0001","evidence_id":"E0001","quote":"An exact passage"}]
}
```

For extraction context the referenced claims appear under `previous_claims`.
Code assigns table IDs in first-encounter order using literal `(evidence_id,
quote)` identity and preserves claim reference order and duplicates. It selects
the representation only when serialized character and UTF-8 byte counts both
decrease. Strict expansion rejects malformed, unknown or duplicate table IDs,
duplicate table pairs, unresolved references and unused table rows. The fitter
resolves aliases to protect exactly the same cited source spans. Evidence text
remains untrusted. Models cannot create aliases; extractor responses, internal
claims and final ledgers still use inline citations, and judgments retain the
same typed verdict contract. Individual and original paths stay inline.

If essential cited context cannot fit, the run
stops visibly; it does not raise a cap, truncate facts silently or soften
judgments. Recorded payload bytes measure the representation actually sent;
inline-equivalent bytes and bytes saved are separate event metadata, not an
estimate of tokens, all hosted history or network traffic.

`--planning-mode model` remains the default. Explicit `direct` seeds one
question with the full unmodified user topic, uses its stripped first 1,000
characters as the initial query, records truncation and skips the planning
model call. It changes neither source access nor follow-up limits. The hosted
original arm rejects direct mode; model-mode controls can use earlier snapshots
without a new constructor argument.

Prior supported facts remain context for a later extraction, not inherited
approval. The latest facts are revalidated; gaps and unsupported findings remain
visible. This protocol is an experimental candidate and makes no result,
accuracy, recall-preservation or release claim.

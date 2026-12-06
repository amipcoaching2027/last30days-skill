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
stay unchanged. Shared exact quotes may be repeated across facts and can make
the serialized payload larger. If essential cited context cannot fit, the run
stops visibly; it does not raise a cap, truncate facts silently or soften
judgments. Recorded payload bytes include those repetitions, but do not measure
all hosted history or network traffic.

Prior supported facts remain context for a later extraction, not inherited
approval. The latest facts are revalidated; gaps and unsupported findings remain
visible. This protocol is an experimental candidate and makes no result,
accuracy, recall-preservation or release claim.

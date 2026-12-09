---
module: ChatGPT development benchmark acquisition
date: 2026-12-09
problem_type: integration-issue
tags: [query-fidelity, bounded-retrieval, regression-testing]
---

# Constructed follow-ups lost their subject

The acquisition helper treated both a free-form initial topic and an already
constructed follow-up as an initial seed. Keeping the first sentence and dropping
the first ` for ` clause removed subjects appended after a missing requirement.
Both native and hosted search used the damaged text.

The fix makes the policy explicit: `--query-policy preserve` in the adaptive
development bridge retains stripped caller text up to 1,000 characters, with
the same text passed into engine dispatch and hosted search. The original arm
requires the existing legacy policy. Ranking text, quotas, credentials and
semantic stages are unchanged. Protocols and acquisition events record policy
and actual search text. This is a development flag, not an installed skill flag.

Regression tests use fictional multi-sentence topics and ordinary `for` clauses,
including a follow-up whose subject appears after a sentence boundary. They
check both native dispatch arguments and hosted payloads, serial/concurrent
paths, length limits, original-arm rejection and unchanged search quotas.

The fixed developer pilot recovered every expected fact, but one extra assertion
lost source scope and elapsed time exceeded the target. A later context-window
experiment passed factual support but needed more calls/time and was reverted.
Thus query fidelity is a verified integration repair, not proof of the overall
research objective. See [the result](../../research-query-repair-results.md) and
[maintainer record](../../memory-bank/20261209_query-repair.md). Keep evaluation
keys and this engineering documentation outside runtime research inputs.

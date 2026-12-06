Add experimental lossless interning of repeated exact citation pairs in batch
judgment and previous-claim context, preserving inline output ledgers and the
same protected source spans and context caps. Add explicit `--planning-mode
direct` to seed the full question without a planning callback; model planning
and individual judgments remain defaults. The batch prompt favors a compact
complete answer with a soft 6–12-fact target while retaining all configured fact
capacity, requested facets and qualifiers. No accuracy or latency improvement
is claimed pending independent evaluation.

---
title: Standalone source scope and requested completeness remain independent
date: 2026-12-09
category: architecture-patterns
module: skills/last30days/scripts/research_agent.py
problem_type: design_decision
component: research_coverage
severity: medium
status: failed-finite-evaluation-reverted
tags: [source-scope, completeness, typed-judgments, evaluation, callback-budget]
---

# Standalone source scope and requested completeness remain independent

A final assertion dropped material applicability that was present in the supplied source context. The one-candidate repair required each experimental fact to carry its own qualifications, removed a soft fact-count target and instructed extraction to return the smallest complete answer to the explicit request. Existing support/completeness judgments, exact quote membership and code-owned quotas stayed separate.

All three final repeated answers in the affected topic avoided the previous scope-failure shape. They still omitted a required distinction while independent coverage declared completeness. The judges treated that distinction as unnecessary inspection. An instruction to omit optional background must not be interpreted as permission to omit an actual requirement; completeness remains a separate semantic question.

The frozen candidate recovered 39/45 regression facts versus the current original's 28/45, but it failed the combined requirements: 110/113 supported assertions, 12/12/10 semantic callbacks, 3/3/2 follow-up cases, 230.0s mean controller time and 2/5 fresh recovery. Two assertions had unverifiable historical-edition attribution; one numerical interval omitted its unit. A matching quote or typed approval cannot supply absent version proof or missing answer text. Unreadable sources are unverified, not proven false.

The eight regression follow-ups comprised three composition/scope corrections, three acquisition/context gaps and two version/context gaps. No redundant-restatement-only trigger was established. Suppressing follow-ups without independently complete evidence would trade away needed coverage. The candidate's longer instructions did not establish a speed gain, and a comparison of whole workflows cannot isolate the prompt change's effect.

The lead rejected `bb7a5d0` and reverted it in `8378d23`, exactly restoring starting source `2e0fc25` before documentation. The failed candidate and all 20 outcomes remain archived. It is not a retained implementation or a proven solution. No second candidate, output correction or live rerun followed. Restored code passed 14,157 tests at 88.70% coverage; tests do not establish research accuracy.

For future authorized work, retain the failure boundary: each assertion needs its own material qualifiers; every explicit requested aspect needs separate completeness evidence; source-edition availability and citation support need their own assessment; and call/latency reductions require measured complete runs. These are engineering lessons, not authorization for another experiment or a guarantee that any proposed design will work.

See the [full result](../../research-support-repair-results.md) and [maintainer record](../../memory-bank/20261209_support-repair.md). This note contains generic mechanisms and aggregates only. Never inject it, answer keys or held-out content into runtime research or an index.

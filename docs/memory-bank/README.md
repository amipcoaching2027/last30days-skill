---
title: Research repair memory bank
date: 2026-12-08
status: under-repair
scope: maintainer-knowledge
---

# Research repair memory bank

This is the maintenance record for the class fork's research workflow. It records what was changed, what was measured, and what still fails. The latest complete comparison, measured on December 6, recovered **14/15** regression facts with **12 semantic callbacks** and **268.3s** mean controller time. The requested 15/15 and retained-speed target remains unmet. New repair work began on December 8; its result is not yet established.

Start with the decision you need:

- [Project brief](20261208_project-brief.md): beneficiary, constraints and acceptance evidence.
- [Current state](20261208_current-state.md): the last verified state and present open work.
- [Attempt history](20261208_attempt-history.md): every failed or interrupted strategy, with comparable units.
- [Decisions](20261208_decisions.md): why defaults, evidence boundaries and controls remain separate.
- [Verified invariants](20261208_verified-invariants.md): software properties supported by tests, with limits.
- [Operations handoff](20261208_operations-handoff.md): freeze, launch, interruption, scoring and publishing procedure.
- [Skill/plugin map](20261208_skill-plugin-map.md): relevant capabilities and deliberately inactive ones.
- [Daily log](20261208_daily-log.md): changes and open loops for the present repair.

[evidence-manifest.json](evidence-manifest.json) maps evidence IDs to immutable byte hashes and workspace-relative artifact paths. The committed [latest results](../research-compact-results.md) and [preceding atomic results](../research-atomic-results.md) remain readable without the raw local artifacts. Raw paths resolve from the workspace containing `work/` and `outputs/`; they are not links to missing files in this checkout.

This bank is **not** research input. Do not pass it to the extractor, judgment stages, case agents, source search, library retrieval or an index. It contains no answer key, held-out topic content, credential or private corpus. The skill's user research-memory feature is a separate product surface. Only aggregate evaluation outcomes and generic engineering lessons belong here.

E11 records the new finite task contract: one candidate, three regression trials in both arms and one fresh pair, with all 20 scores frozen before identity join. Implemented opt-in facet and concurrent interfaces await live assessment. The [benchmark reference](../research-benchmark.md) describes the unchanged quotas and new query/callback accounting; it does not claim a measured improvement.

Shareability: this operational summary is suitable for repository review. Full source/evidence artifacts have their own access and integrity records. Link candidates: the protocol, result reports and concurrency solution note. Keywords: requested-facet coverage, typed judgments, callback accounting, context limits. Counter-question: does a faster complete workflow still preserve source support and exposure boundaries on a fresh case?

---
title: Research optimization attempts and adverse evidence
date: 2026-12-08
status: historical-record
measurement_date: 2026-12-06
---

# Research optimization attempts and adverse evidence

Each row describes a separate phase. Do not pool them, select the best output across them, or reinterpret an earlier failure as a later success. Live sources, model behavior and shared scheduling vary. The phase's own contemporaneous original control is the comparison where available.

| Phase / evidence | Runtime snapshot | Regression recovery | Semantic callbacks | Mean controller seconds | Outcome |
|---|---|---:|---:|---:|---|
| First batch / E01 | `42a3434` | 12/15 | 11 | 230.8 | Failed recall preservation |
| Gap-retention repair / E02 | `af40732` | 13/15 | 11 | 171.8 | Faster; failed recall preservation |
| Atomic-fact batch / E03 | `95c98c2` | 13/15 | 15 | 295.6 | Failed coverage and speed; fresh-case recovery 0/5 after context overflow |
| Compact execution / E04–E05 | `65fcff4` | Unscored | Incomplete | Unknown full failed time | Five complete, one interrupted, two unstarted; no quality join |
| Compact infrastructure recovery / E06 | `65fcff4` | 14/15 | 12 | 268.3 | Failed 15/15 and retained-speed gates |

In E06, the freshly executed original one-pass reference recovered 9/15 with 3 semantic callbacks and 81.9s mean. Both arms recovered 5/5 on the fresh case. All 73 retained optimized regression assertions were source-supported and their attached citations were verified. These are fixed-case assessment results, not general accuracy claims.

The earlier 31-call individual control recovered 15/15 at 295.6s in E01. The later E03 individual control recovered 14/15 with 42 semantic calls at 361.5s. Both are historical references for E06 and must be labelled noncontemporary. The original reference is pinned upstream retrieval plus controlled one-pass ChatGPT extraction, not every original slash-command host experience.

The interrupted phase remains adverse evidence: its two completed optimized arms alone used 542,361.689ms of controller time, already above the 515,442.487ms three-topic limit. The interrupted arm's observed elapsed lower bound is 216,834.736ms; its actual full elapsed time is unknown. Do not substitute zero or erase this effort when describing the recovery.

Cost/exposure: serialized regression payload bytes were 186,835 (E01 batch), 181,064 (E02), 279,028 (E03), and 268,126 (E06). E06 also used 9 hosted-web callbacks. These omit host history, wrappers and transport. Direct model API counters/charges were zero by execution path; hosted cost/tokens are unknown. Public evidence only was authorized; per-agent file boundaries were instructed, not hardened OS sandboxes.

Reuse the generic lessons in [verified invariants](20261208_verified-invariants.md), and use [decisions](20261208_decisions.md) to decide when a new experiment is justified. Exact artifact paths/hashes are in the [evidence manifest](evidence-manifest.json); no key or held-out content is reproduced here.

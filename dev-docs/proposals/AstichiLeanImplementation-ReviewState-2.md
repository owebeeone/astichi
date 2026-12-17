# Astichi Lean implementation — State-AXIS REVIEW

**Review object:** Round 2, `992147b..5195d6d`, against `AstichiLeanImplementation-RemPlan.md` and requirements draft `137e832`.
**Baseline:** Astichi `5195d6d144ad20934522ae7e2ca7fb9ca63915f4`, Lifecycle `e247dc9561c9480d6ef1d28079fd394f1659f515`. Both clean and unchanged at start and finish.
**Date:** 17 December 2026
**Axis:** State transitions and evidence integrity. Independent, adversarial, read-only and peer-blind.

**Verdict: NO-GO** — One residual P2 blocks. I pre-commit to GO on closure as specified.

| Prior finding | Closure |
|---|---|
| P2-1 | Closed. Discarded key disappears and shared live use remains mandatory. |
| P2-2 | Partial. Original spellings pass, equivalent captures remain. |
| P2-3 | Closed. Stable fingerprints permit publication. Drift prevents it. |

**Changed range:** Reviewed observer, translator, contracts, fixtures, runner, tests and documentation. No new architectural root.

## 0. Evidence base

Three named non-filesystem regression tests passed on both engines. Exercised `run_open.py:93–105` with in-memory source and publication mocks. Retraced fingerprint ordering at lines 141–143 and 294. No builds.

## Problem, requirement provenance, and scope

The requested open representation requires binding fidelity before materialization under requirements 182–186. The experiment can enforce this locally. Production packages and infrastructure remain reference-only.

## 1. Findings

### [P2-2] Exception capture checks compare raw spellings

`translate.py:127` and `open_fragments.py:252` miss `def RuntimeError__astichi_keep__(state): astichi_hole(body)` filled with `raise RuntimeError()`. Both engines emit a parameter-free stage predicting RuntimeError. Materialization strips the suffix and invocation raises TypeError. Binding `fn__astichi_arg__` to `RuntimeError__astichi_keep__` or `ＲuntimeError` reproduces it. Resolve effective names or conservatively refuse these spellings before generating executable stages. Add all three regressions.

## 2. Invariant analysis

Flat translation catches these captures, preventing completed correspondence evidence. Intermediate representations remain incorrect.

## 3. Risks and next action

Extend capture checks and rerun both engines under the documented stable-checkout assumption.

# Astichi Lean implementation — Code-AXIS REVIEW

**Review object:** Astichi `992147b..5195d6d`, experiment remediation against DRAFT requirements at `137e832`.  
**Baseline:** Astichi `5195d6d144ad20934522ae7e2ca7fb9ca63915f4`, yidl-lifecycle `e247dc9561c9480d6ef1d28079fd394f1659f515`. Clean at start and end.  
**Date:** 17 December 2026  
**Axis:** Code and composition fidelity. Independent, adversarial, read-only. Peer-blind. Filed verbatim by the lane owner.

**Verdict: NO-GO** — P0-1 remains partially open. I pre-commit to GO upon closure as specified.

| Prior finding | Closure |
|---|---|
| P0-1 | Exact literal and bound spellings fixed. Equivalent spellings bypass admission. |
| P2-1 | Closed. Dead arguments disappear and shared live uses remain required. |
| P2-2 | Closed. Intermediate wiring premise retained until binding. |

**Changed-range analysis.** Reviewed all experiment changes against `AstichiLeanImplementation-RemPlan.md`, including input fingerprints. No new architectural root.

## 0. Evidence base

Three named regression tests passed per engine. Inspected regenerated `Simple`, `LateBinding` and `ErasedKey` Lean declarations via in-memory `collect(1)`. Ran additional capture probes on both engines. No builds.

## Problem, requirement provenance, and scope

The user requires faithful semantics before materialisation. Requirements 182–186 require accounting for capture or rejecting unsupported bindings. This remains locally achievable without changing production Astichi or reference dependencies.

## 1. Findings

### [P0-1] Exception capture check compares raw spellings

`translate.py:127–128`, `open_fragments.py:252–253`. Insert `raise RuntimeError()` into `def RuntimeError__astichi_keep__(state): astichi_hole(body)`. Both engines admit a closed application modelling `fail`, yet the emitted function raises `TypeError`. Binding `name__astichi_arg__` to `RuntimeＥrror` (fullwidth E) reproduces this after Python identifier normalization. Flat translation correctly refuses both, too late for the generated composition.

Resolve effective names before admission or conservatively reject unsupported spellings. Regress both variants alongside existing controls.

## 2. Invariant analysis

`LateBinding.stage1` uses `exact wire`, later stages use `rfl`. `ErasedKey.independent` quantifies over the discarded index.

## 3. Risks and next action

Close P0-1 across effective identifier spellings and replay both engines.

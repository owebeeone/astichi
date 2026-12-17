# Astichi Lean implementation — Code-AXIS REVIEW

**Review object:** Astichi `16aca473b58e5262dbcf15278bac1a5f4d524d47..992147b237bf512884ed47115aa07e1e610a9a9e`, `dev-docs/experiments/astichi-lean` and `dev-docs/README.md`, aggregate implementation gate against DRAFT requirements dated 17 December 2026.  
**Baseline:** Clean working trees read directly. Astichi `992147b237bf512884ed47115aa07e1e610a9a9e`, yidl-lifecycle `e247dc9561c9480d6ef1d28079fd394f1659f515`. Both verified unchanged at start and end.  
**Date:** 17 December 2026  
**Axis:** Code, interfaces, composition and compatibility. Independent, adversarial, read-only. The other axis runs in parallel. Nothing here relies on it. Filed verbatim by the lane owner.

**Verdict: NO-GO** — One P0 and two P2 findings block. I pre-commit to GO on a revision that resolves P0-1, P2-1 and P2-2 as specified.

---

## 0. Evidence base

Read requirements via `git show 137e832:dev-docs/proposals/AstichiLeanRequirements.md`, design §§1–6, implementation plan phases 1–5, active summary §§1–3 and 5–10, coding rules, experiment documentation, `translate.py:1–276`, `open_fragments.py:1–366`, `open_contract.py:1–68`, `open_cases.py:1–312`, `Open.lean:1–103`, runner and observation code. `python -B test_open.py` passed 13 tests per engine. Used in-memory probes, no Lean builds.

## Problem, requirement provenance, and scope

The user requires generated semantics before closure, composed through successive fills. The earlier output model lacked that link. Public Astichi operations suffice for the probes. Corrections belong exclusively in the experiment. No dependency or infrastructure changes are necessary. Production Astichi, YIDL and Lifecycle remain reference-only.

## 1. Findings

### [P0-1] Exception recognition ignores the resolved binding

`translate.py:130–135,205–212`, `open_fragments.py:258–267`. Compile `def name__astichi_arg__(state): astichi_hole(body)`, insert `raise RuntimeError()`, bind `name` to `RuntimeError`. Both engines emit a function whose invocation raises `TypeError` because the global constructor resolves to the function itself. `closed_model` generates `fail` on both sides of `materialized`. Requirements 182–186 demand capture handling. Check exception identity across binding and flat translation or mark unsupported. Regress this case alongside an unshadowed control.

### [P2-1] Discarded fallback retains its external demand

`translate.py:152–160`, `open_fragments.py:283–301`. Put `state._y_require_active_transaction(astichi_bind_external(deferred))` inside a defaulted `body` in `def f(state)`. Insert `pass`. Both engines close to `pass`, yet `application(closing=True)` raises `Root.deferred: unbound`. Track fallback ancestry per key use and discharge exclusively discarded uses. Test replacement, absence and a shared live use against requirements 52–56.

### [P2-2] Intermediate guard obligations lose the wiring premise

`open_contract.py:49–60`. Insert `pass` into `guard_source` before binding `group=1`. `stage1` asserts protection for every index with owner 1. Index 0 active and owner 1 inactive refutes it. The generated `rfl` cannot establish wiring. Preserve the equality premise until resolved, then test both operation orders through Lean. Requirements 88–91 require retaining outstanding conditions.

## 2. Invariant analysis

Tests confirmed tie ordering, distinct reused occurrences, cycle rejection, path-bearing unknowns and missing-export refusal. An inspected indexed partial assembly retained its nested address and withheld execution.

## 3. Risks and next action

Shared translation rules can conceal binding errors. Correct the three local defects and replay both engines with the new regressions.

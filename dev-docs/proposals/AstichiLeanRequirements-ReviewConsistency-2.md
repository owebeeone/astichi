# Astichi Lean requirements — CONSISTENCY-AXIS REVIEW 2

**Review object:** `dev-docs/proposals/AstichiLeanRequirements.md`, discussion draft at `52986cc7c9ecd05a822564842be2d7723af9957d`
**Baseline:** Astichi `f1dc56af6000e465912ef7011cf96c3331b80534`
**Date:** 17 December 2026
**Axis:** Internal consistency, controlling contracts and architectural feasibility. Independent, adversarial, read-only. The other axis runs in parallel. Nothing here relies on its current report. Filed verbatim by the lane owner.

**Verdict: GO** — prior finding closed. No new findings.

---

## 0. Evidence base

`git rev-parse HEAD` and `git status --short` confirmed the same clean snapshot at both boundaries. `git show` confirmed the parent. Read `AstichiLeanRequirements-RemPlan.md`, `git diff HEAD^ HEAD`, draft lines 40–100, `dev-docs/AstichiSingleSourceSummary.md` lines 154–169, `tests/test_build_merge.py` lines 36–95 and `tests/test_lower_engine_materialization_subset.py` lines 105–125. Inspected tests without executing them.

## Problem, requirement provenance, and scope

Universal guarantees over valid completions require the mathematical representation to select the branch Astichi executes. The previous wording permitted a false guarantee by selecting a discarded fallback. The existing materialisation rule supplies the necessary correction. Only the authorized requirements draft changed. The index remains accurate. No implementation, interface or dependency changes are necessary for this clarification.

## 1. Prior-finding closure

| Finding | Status | Evidence |
|---|---|---|
| P3-1 — fallback selection lacks an explicit condition | Closed | Lines 52–61 specify local insertion presence, ordering, discarded nested demands and supplied `pass` behaviour. |

## 2. Changed-range and invariant analysis

The revised rule matches all four original examples. An unfilled site returns 1. A supplied `return 2` replaces that fallback. Contributions registered in reverse order execute in declared order. A replaced fallback containing an unresolved nested hole contributes no demand.

The raising-fallback example correctly disproves unconditional rejection across both completions. A supplied `pass` selects the insertion branch while remaining an execution identity. This agrees with sequence semantics at lines 65–79 and universal coverage at lines 93–98. No other draft sections changed.

## 3. Risks and next action

The eventual model must preserve insertion presence through branch selection, including when simplifying no-op statements. Proceed to planning with the revised example as a falsification case.

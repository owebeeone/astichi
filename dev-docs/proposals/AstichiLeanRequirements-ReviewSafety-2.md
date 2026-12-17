# Astichi Lean requirements — SAFETY-AXIS REVIEW 2

**Review object:** `dev-docs/proposals/AstichiLeanRequirements.md` and index entry, discussion draft at `52986cc7c9ecd05a822564842be2d7723af9957d`  
**Baseline:** Astichi `f1dc56af6000e465912ef7011cf96c3331b80534`  
**Date:** 17 December 2026  
**Axis:** Mathematical soundness and safety of composition. Independent, adversarial, read-only. No current-round peer report consulted. Filed verbatim by the lane owner.

**Verdict: GO** — P2-1 closed. No remaining findings.

---

## 0. Evidence base

`git rev-parse HEAD`, `git show -s` and `git status --short` confirmed the specified snapshot, parent and clean tree at both boundaries. `git diff HEAD^ HEAD` showed one draft hunk and no other changes. Read the remediation plan, revised draft lines 40–105, `AstichiSingleSourceSummary.md` lines 154–169 and 784–789, `tests/test_build_merge.py` lines 36–96 and `tests/test_lower_engine_materialization_subset.py` lines 105–126. Inspected test assertions without executing tests.

## Problem, requirement provenance, and scope

The user requires faithful representation and universal guarantees across valid completions. The previous fallback wording could conceal a completion that violates a contract. The revision clarifies existing materialization semantics within the authorized requirements document. No implementation, interface, dependency or infrastructure change is necessary. All dependencies remain reference-only.

## 1. Prior-finding closure

| Finding | Status | Evidence |
|---|---|---|
| P2-1 — Missing fallback selection condition | Closed | Lines 52–61 specify local insert presence, ordered replacement, discarded nested demands and the supplied no-op counterexample. |

## 2. Changed-range and invariant analysis

The revised rule selects the raising fallback when no insertion targets the site. An inserted `pass` selects the replacement branch and completes normally. An inserted `return 2` propagates its return. Consequently, unconditional rejection across these completions is false.

Existing test assertions corroborate unfilled fallback execution, replacement, ordered insertion and removal of unresolved fallback demands. The revision distinguishes selection from execution effects and preserves the sequencing and non-vacuity requirements at lines 69–103. No regression identified.

## 3. Risks and next action

The proposed correspondence between Lean and executable Python remains an explicit research question. Proceed to planning without treating this requirements verdict as evidence that the correspondence has been established.

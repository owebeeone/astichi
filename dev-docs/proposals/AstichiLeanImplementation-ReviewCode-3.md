# Astichi Lean implementation — Code-AXIS REVIEW

**Review object:** Astichi `5195d6d..3243725`, second remediation against DRAFT requirements at `137e832`.  
**Baseline:** Astichi `3243725f37a19e85459be8a02da39124d9a4ae90`, yidl-lifecycle `e247dc9561c9480d6ef1d28079fd394f1659f515`. Both clean and unchanged at start and end.  
**Date:** 17 December 2026  
**Axis:** Code and composition fidelity. Independent, adversarial, read-only. Peer-blind. Filed verbatim by the lane owner.

**Verdict: GO** — No open findings.

| Prior finding | Closure |
|---|---|
| P0-1 | Closed across literal, bound, marked and Unicode-normalized spellings. |
| P2-1 | Closed previously. Fallback liveness unchanged. |
| P2-2 | Closed previously. Wiring premises unchanged. |

**Changed-range analysis.** Reviewed the experiment diff against `AstichiLeanImplementation-RemPlan-2.md`. Shared constructor admission covers parsed names and explicit bindings. No new architectural root.

## 0. Evidence base

Read `translate.py:49–61,138–143`, `open_fragments.py:255–263`, revised documentation and exception tests. Ran `OpenTests.test_exception_identity` on both engines with `-B`. Additional in-memory probes inspected prebound composables and generated intermediate declarations. No Lean builds.

## Problem, requirement provenance, and scope

Requirements 182–186 demand capture handling before applying composition proofs. Conservative refusal addresses the demonstrated false composition within the authorized experiment. Dependencies remain untouched.

## 2. Invariant analysis

Both engines reproduced `TypeError` for captured constructors and `RuntimeError` for ordinary controls. Literal and bound keep suffixes, fullwidth E and fullwidth R all withheld executable claims. Prebound inspection retained structural trees with unknown effects. Ordinary bindings preserved executable open stages.

## 3. Risks and next action

Other global bindings remain trusted as documented. Accept the Code gate for the restricted experiment.

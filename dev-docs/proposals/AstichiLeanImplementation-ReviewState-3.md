# Astichi Lean implementation — State-AXIS REVIEW

**Review object:** Round 3, `5195d6d..3243725`, against `AstichiLeanImplementation-RemPlan-2.md` and requirements draft `137e832`.
**Baseline:** Astichi `3243725f37a19e85459be8a02da39124d9a4ae90`, Lifecycle `e247dc9561c9480d6ef1d28079fd394f1659f515`. Both clean and unchanged at start and finish.
**Date:** 17 December 2026
**Axis:** State transitions and evidence integrity. Independent, adversarial, read-only and peer-blind.

**Verdict: GO** — No outstanding findings.

| Prior finding | Closure |
|---|---|
| P2-1 | Closed in round 2. Fallback liveness unchanged. |
| P2-2 | Closed. Equivalent constructor captures now rejected. |
| P2-3 | Closed in round 2. Publication checks unchanged. |

**Changed range:** Inspected translator, observer, tests and documentation. No new architectural root.

## 0. Evidence base

Ran `OpenTests.test_exception_identity` with bytecode writing and engine matrix disabled. Both Python and native passed. Additional in-memory inspection covered prebound keep suffixes and combined fullwidth characters.

## Problem, requirement provenance, and scope

Open composition requires binding fidelity under requirements 182–186. Conservative refusal resolves the demonstrated capture locally. Changes remain within the experiment and review documents. Production packages and infrastructure remain reference-only.

## 2. Invariant analysis

`translate.py:49–59,142` normalizes identifiers and refuses ambiguous markers. `open_fragments.py:258–262,350–361` checks bindings and preserves unsupported structure. Both insertion orders withheld captured stages and flat claims. Actual emitted functions raised TypeError. Ordinary controls retained RuntimeError behavior.

## 3. Risks and next action

External global bindings remain trusted. Accept the State gate and record the owner's separate Lean replay results.

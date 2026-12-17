# Astichi Lean implementation review · 17 December 2026

**Accepted for the restricted open-fragment experiment at Astichi
`3243725f37a19e85459be8a02da39124d9a4ae90`** with reference-only Lifecycle
`e247dc9561c9480d6ef1d28079fd394f1659f515`. Both reviewers reported GO.
No open findings against this scope.

The user requested generation of a Lean representation from each composable
with holes still open, and composition as insertions occur. The controlling
[original requirements](AstichiLeanRequirements.md) are unchanged from
`137e8329ae349636fe5b81b228b7f63cb333e6d1`. The
[implementation coverage table](../experiments/astichi-lean/OpenFragments.md)
distinguishes structural representation, model proofs, Python observations
and unsupported obligations. Production repositories and dependencies were
reference-only. No public interface was frozen.

## Aggregate review

Two independent reviewers assessed code and composition fidelity, and state
and evidence integrity. The original reviewers retraced their findings after
each correction. Two remediation rounds addressed four distinct defects.

| Revision | Code | State | Disposition |
|---|---|---|---|
| `992147b` | [NO-GO](AstichiLeanImplementation-ReviewCode.md) | [NO-GO](AstichiLeanImplementation-ReviewState.md) | [Four corrections](AstichiLeanImplementation-RemPlan.md) |
| `5195d6d` | [NO-GO](AstichiLeanImplementation-ReviewCode-2.md) | [NO-GO](AstichiLeanImplementation-ReviewState-2.md) | [Residual name capture](AstichiLeanImplementation-RemPlan-2.md) |
| `3243725` | [GO](AstichiLeanImplementation-ReviewCode-3.md) | [GO](AstichiLeanImplementation-ReviewState-3.md) | All findings closed |

Both reviewers independently reproduced a discarded fallback retaining a
key and the model predicting the wrong exception after name capture.
The initial correction missed equivalent spellings. Both reviewers found
that escape and confirmed closure after the second correction. The other
two findings concerned a missing ownership premise before binding and
report hashes computed after inputs could change. No new architectural
causes were reported.

## Owner verification at the accepted revision

After a clean Lake build, both engines independently replayed four open
theorems before insertion. Nine common laws passed. Each engine passed
17 observer tests and 112 generated checks including 45 trace comparisons.
A wrong-owner proof was refused. Recorded inputs matched their hashes.
The earlier output and reuse experiments also passed.

The focused Astichi run passed all 180 tests in the descriptor, parameter
hole, build merge and lower engine materialisation subset modules. This
run excludes the [separate assembler findings](../experiments/astichi-lean/Findings.md).
The review does not certify arbitrary Python, all YIDL production choices
or collection and rollback behaviour. Those obligations remain unsupported.

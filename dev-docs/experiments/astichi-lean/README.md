# Astichi Lean guard experiment

Start with the [open-fragment implementation and requirements check](OpenFragments.md).
It generates Lean before binding and composes definitions at insertion time.

## Earlier output experiment

**Decision, 17 December 2026.** Proceed to a narrow YIDL selection study if
authorised. One proof survived both a nested composition and a real scalar
setter translated to a restricted model. A general verifier for Python remains
out of reach of this experiment. See the [implementation plan](../../proposals/AstichiLeanImplementationPlan.md)
and [separate findings](Findings.md).

## Reproduce

From the Astichi root with the existing sibling Lifecycle checkout, both
member virtual environments, the local native build and Elan on PATH, run

```sh
cd dev-docs/experiments/astichi-lean
../../../.venv/bin/python -B check.py
```

Use only trusted checkouts. The runner executes the Lifecycle golden class
factory and in-memory mutations. It never overwrites the golden. A successful
run writes local `Evidence.lean` and `results.json`. The latter records input
hashes, revisions, tool versions, source locations, occurrence paths, traces,
audit and timing. Only a successful process exit counts. Lake builds the
generated propositions, checks the audit against propext, Classical.choice
and Quot.sound, then the runner replays all three modules with leanchecker.
No Mathlib, Python translator dependency or package installation is needed.

Run at Astichi 16aca47 plus this experiment and Lifecycle e247dc9.
Lean 4.37.0 checked 14 library theorems plus two instances each of the
nested and setter rules and 18 trace equalities. Both requested engines
used CPython 3.14.3 with the matrix disabled. CPython 3.12.12 ran the same
Lifecycle golden for each after AST comparison. This counts nine distinct
cases twice. The clean Lake build took about 2.1 seconds locally, excluding
capture, Python execution and checker replay.

## What connects the two sides

| Stage | Evidence and boundary |
|---|---|
| Authoring | [Observer](observe.py) records source, syntax with positions, emitted view, shape and placement. Identifier binding is separate from insertion. Positional, named and elif sites are structural only. Uninterpreted calls retain syntax and location. |
| Assembly | Recorded target path, payload, occurrence and order distinguish repeated uses and ties. A supplied empty signature closes a mandatory parameter site. Absence fails. An explicit pass discards the nested fallback demand. A closed equivalent AST has no recoverable insertion history in this probe. |
| Closure | Guard.body → Extension.updates imports the exported state and writes 1 then 2. Exact AST comparison checks order and binding before lowering. The Lifecycle template uses explicit identifier and slot binds and the untouched comparison fallback. |
| Independent intent | The audit field in the completion-failures declaration names its group. The harness supplies default and audit at indices 0 and 1. It reads the instantiated map back and checks both call sites against that declaration. |
| Model | [Model](Model.lean) interprets statements and a terminating guard. [Contracts](Contracts.lean) defines rejection independently. [Runner](check.py) specialises the same inactive theorem with extracted arguments. |
| Execution | [Lifecycle probe](lifecycle.py) admits one registered setter shape with two variable literals. It traces helper calls and entry at the first comparison-path line. A write is inferred from the final working slot on fresh instances. This cannot detect a transient write restored before observation. |

## Results by obligation

| Scope and claim | Outcome | Evidence or remaining premise |
|---|---|---|
| Model sequence, selection and stopping | Proven | Identity, associativity, concatenation and abrupt exit preserve the prefix state. Selection precedes reduction. |
| Model fallback always raises | Disproven | Supplying pass replaces the raising fallback. |
| Open model guard with correct owner | Proven | For every state and continuation, an inactive owner raises RuntimeError without entry or changes to either field slot. Lookup may populate bookkeeping. An authorised call invokes the continuation on the post-lookup state with entry recorded. |
| Model rejection survives filling the hole | Proven | Empty, comparison and nested continuations reuse the same rule. A bypass reaching an immediate throw and an always-rejecting guard fail the controls. |
| Wrong first or both keys still protect the field | Disproven | wrongFirst and wrongBoth use the unrelated active group. The former returns early on equality. The latter writes 2. |
| Extracted nested and setter models | Proven | Per-engine instances require the stated key mapping and helper semantics. Setter proofs cover arbitrary proposed natural numbers and inactive states. |
| Recorded traces equal model projections | Proven | Lean checks supplied data. A temporary flipped error bit failed at the first trace. |
| All executions of the Python setter refine the model | Unsupported | Trusted recogniser, instrumentation, scope, descriptor dispatch, helper and Python semantics. |
| Every YIDL selection satisfies the guard premises | Unsupported | No production-selection semantics or general substitution proof in this milestone. |

A missing proof of a modelled obligation is unproven. Unsupported syntax
cannot pass as a no-op. A successful experiment includes expected failures
and confers no Python certification.

The five original observations cover idle, unrelated activity with equal
and changed values, and authorised change and equality. Wrong first and
both keys reproduced the model witnesses. A wrong second key still rejected
but failed wiring. Swapping the map with unchanged literals allowed a write.
A shadowing nested update, same-scope yield and enclosing handler each
failed admission. These are deliberate changes to copies. No defect in the
unmodified setter was observed.

## Reuse and next decision

The fixed prototype cost was 196 lines of Lean and 592 lines of Python
including fixtures and orchestration, counting blank lines. The generated
file was 137 lines. Replacing a continuation inside the admitted model
required zero edits to the guard theorem and no proof repair. Each direct
trace still needs a concrete input, execution and generated equality.
Each new Python shape still needs admission and semantic justification.
There is no measured human-time break-even or evidence of unchanged
generality. Extending the recogniser is the real cost to measure next.

The next study should derive the group and both call sites from the
production choices, including overrides and discarded branches. Require
a missing-branch counterexample before claiming coverage. The present model
assumes terminating lookup, valid candidate and transaction IDs on active
paths, scalar equality and ordinary descriptor dispatch. It excludes
suspension, arbitrary callbacks, collection edits and rollback. No production
or workspace changes are implied.

See the [follow-up comparison of proof reuse and Python checks](Reuse.md).

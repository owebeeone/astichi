# Astichi Lean requirements

Discussion draft · 17 December 2026

**Can we prove a property of an Astichi fragment while its holes are still
open, and show that filling those holes preserves the property?**

This project brief proposes a research experiment. Only this document and its
index entry are in scope for the current task. Astichi's implementation, YIDL,
Lifecycle, Lean, PastaLean and Proglib are reference-only. The draft makes no
public API, dependency or packaging decision.

## What we want to establish

A fragment author should be able to state a behavioural contract once. A
composition author should be able to tell which bindings and insertions
preserve it, and which obligations remain. A proof about one finished class
is useful evidence for that class. The research goal is a reusable theorem
about a family of compositions.

## Agreed requirement — every composable has a mathematical representation

Every Astichi composable, including one with open holes or unbound parameters,
must have a mathematical representation without requiring the author to opt in
or supply a correctness claim. Representation must also work for a fragment
that violates its intended contract. For example, a guard bound to the wrong
transaction group must retain that binding in the model so a counterexample
can expose the error.

Keep three questions separate. What does the model describe? Does the
contract hold in that model? Does the model faithfully describe the Python?
A false contract is a legitimate result. A model that silently corrects the
program is a translation defect.

The first experiment may cover a subset. Where semantics remain unknown,
preserve the construct and identify the missing semantics explicitly. Record
any resulting proof obligations or assumptions. Structural coverage alone
does not establish semantic coverage.

### Minimum case — a no-op

The representation must include a no-op for a statement fragment that does
nothing. For every initial state it completes normally, leaves the state
unchanged and passes control to the next statement. Inserting it before or
after another statement must preserve that statement's observable behaviour.

An open hole stands for a possible insertion. It becomes a no-op only when
the composition rules give it empty statement behaviour. An unknown effect
cannot safely be treated as a no-op. The Python value `None` is a value in
its own right.

For a defaulted block hole, select the fallback only when no local insert
shell targets that site. Otherwise sequence the supplied insertions in
composition order and discard the fallback, including its nested demands.
Branch selection depends on the presence of an insertion, even if its
execution has no effect.

For example, suppose the only statement in a function is a defaulted block
hole whose fallback raises `RuntimeError`. Leaving it unfilled must raise.
Supplying `pass` instead must complete normally. A proof of unconditional
rejection over both completions would therefore be false.

### Statement holes compose in sequence

A composable consisting solely of a statement hole denotes a function from
an ordered sequence of statements to a statement. The hole supplies the
sequencing rule even when the enclosing fragment has no code of its own.

| Outcome of the next statement | Meaning for the rest of this sequence |
|---|---|
| Normal completion | Run the next statement with the resulting state. |
| Return | Skip the remainder and propagate the return value and resulting state. |
| Escaping exception | Skip the remainder and propagate the exception and resulting state. |

Use the order determined by composition. An admitted empty sequence without
a fallback is the identity. Stopping the sequence does not roll back earlier
effects or bypass an enclosing `finally`. The enclosing construct determines
how to handle the propagated outcome. Account for other transfers such as
`break` and `continue` when modelling loops.

The reusable proof obligation quantifies over every admitted suffix. After
a return or escaping exception, replacing that suffix cannot change the
execution outcome, assuming the replacement preserves the earlier bindings
and scope. Check those assumptions separately during composition.

### Composition can introduce more holes

Filling a hole with another open composable produces a larger open
composable. Its representation must retain the inserted fragment's remaining
holes, their locations and bindings, and any conditions still needed for the
proof. The same rule applies at every subsequent insertion.

For an open fragment, state the guarantee over **all valid completions**.
For a YIDL production, derive the possible contributions from its matchers,
conditions, ordering and bindings across valid inputs. Include fallbacks and
explicit empty contributions where allowed. An unresolved required parameter
hole has no executable result. An explicitly supplied empty parameter list
can produce a valid signature.

The proof may cover a wider class of fragments than YIDL selects. In that
case, show that every reachable choice meets the proof's assumptions. A
missing case is an outstanding obligation. Check that valid completions
exist so an empty set of choices cannot make the theorem pass vacuously.

## Agreed requirement — contracts at both Astichi and YIDL levels

**Astichi authors** can attach a contract to an individual composable. State
the assumptions on inputs, bindings and holes, and the invariant or outcome
the fragment guarantees under those assumptions. The fragment still has a
meaning when no contract is attached or a proposed guarantee is false.

**YIDL authors** can require properties of a concept or production and state
when each applies. A requirement on a managed field belongs with its definition.
It can span several generated methods and need not be expressible as a property
of any single fragment. The claim must be independent of the choice of snippets.

For every valid input satisfying the applicability condition, show that the
selected fragments meet each other's assumptions and jointly imply the YIDL
contract. A symbolic proof may cover many inputs at once. Account for relevant
bindings, nested selections and fallbacks. If a case remains open, identify
the input condition and outstanding obligation. Declaring a requirement does
not prove it.

### Example obligations for a managed field

| Applies when | Required behaviour |
|---|---|
| A managed field is generated | Provide a setter for the declared field and guard it with its owning transaction group. |
| The owning group is inactive | Reject assignment with `RuntimeError` and preserve the current and working field values. |
| A field uses `thaw=list` and `freeze=tuple` | During a healthy active transaction, first working access creates the editable list from the current tuple. Ordinary reads do not initiate this conversion. |
| An edited collection with that policy commits successfully | Freeze the working list into the next committed tuple. |
| A pending edit is rolled back | Discard the working edit and retain the previous committed value. |

The collection example assumes immutable elements. The conversions copy only
the outer container. A guarantee about nested mutable values would require
additional isolation assumptions. The collection and rollback obligations
illustrate the intended scope of YIDL contracts beyond the first guard proof.

## First example for discussion

Consider a managed scalar field with an owning transaction group. An attempted
assignment through its setter when **that group** is inactive must raise
`RuntimeError` and leave the field's current and working values unchanged.
This includes assigning the existing value and having a different group active.
Creating an internal group manager during lookup is permitted. The contract
observes the field through its shared state, without requiring heap equality.

Take the owner from the declaration independently of the key the generated
guard actually checks. Otherwise a generator that uses the wrong key could
satisfy a contract derived from its own mistake.

| Situation | Expected observation |
|---|---|
| No group active | Raise before entering the continuation. Preserve both values. |
| Only a different group active | Same rejection, even for an equal value. |
| Owner active and all other guard checks pass | Reach the continuation. Its own checks may still reject the write. |
| First guard bound to the wrong active group | An equal-value early return exposes the missing rejection. |
| Both checks bound to the wrong active group | A changed value can expose an unauthorised write. |

The last two rows are deliberate mutations. They are not reported defects in
Lifecycle. The positive case excludes a guard that simply rejects every write.

For example, fill the statement hole after the transaction guard with a
comparison that returns early on equality and contains another hole for the
update. Prove once that rejection skips the entire continuation. To reuse
that proof, establish that every allowed completion keeps the correct owner
binding, reaches the guard before any write or early return, and propagates
the error to the caller. A statement that introduces `yield` into the setter
can change the whole function into a generator even if it appears after the
guard. Shape compatibility alone cannot justify the proof.

## Proposed requirements

1. **Represent an open fragment.** Identify the control flow, external bindings,
   holes and scope relationships needed to express the contract before
   materialisation. Determine what the existing API supplies before proposing
   an extension.
2. **Give the fragment a meaning in Lean.** Model normal and exceptional
   execution, including state visible after an exception. Keep the owning
   group, proposed value and continuation symbolic. State the assumptions
   about transaction lookup, field assignment and shared state explicitly.
3. **Prove preservation under composition.** Show why an admitted insertion
   cannot bypass the guard or change the binding it observes. An arbitrary
   Lean continuation models execution after the guard. Python insertion can
   also change the enclosing scope before execution. Account for name capture,
   substitution and evaluation order, or reject unsupported cases explicitly.
4. **Connect the proof to Astichi.** Trace a real template through binding,
   composition and materialisation. Establish which transformations preserve
   the model, which require checking each output and which are trusted.
   A hand-written Lean analogue alone cannot establish Python behaviour.
5. **Make the result falsifiable.** Check the theorem with Lean, report its
   assumptions, and test the two wrong-key variants above. Include a fragment
   that attempts to shadow a guard binding. Distinguish a counterexample from
   an unsupported construct or an inconclusive proof attempt.

## Verification outcomes

Report one outcome per obligation and identify the claim, its scope (model,
template, individual output or generator), assumptions and supporting evidence.
Trace failures to the source fragment, hole, binding or production as applicable.

| Outcome | Evidence |
|---|---|
| Proven | Lean checked the stated theorem under the declared assumptions. |
| Disproven | A checked counterexample or negation refutes the claim within its domain. |
| Unproven | The claim is modelled but proof search failed, timed out or left an obligation open. |
| Unsupported | Required semantics are missing or cannot be faithfully represented yet. |

For a mandatory contract, only a proven result at the requested scope passes.
Report conditional results with their premises. Unmet premises, proof holes,
unapproved axioms or a missing link to executable behaviour cannot establish
an unconditional guarantee about generated Python. CI integration remains a
future decision.

## Evidence and remaining uncertainty

In isolated experiments, Lean 4.37 checked a guard model with a symbolic
continuation and a wrong-key counterexample. A native Lean version and an
adapted PastaLean heap version both worked. Separate Python experiments
exercised real generated setters and deliberately mutated bindings. These
results leave the connection between the two experiments unproved.

The [public composable interface](../../src/astichi/model/composable.py)
exposes metadata and executable output. The first investigation should compare
those views with the [composition descriptors](../../src/astichi/model/descriptors.py)
and the [current description of hygiene](../AstichiSingleSourceSummary.md).
Record where each required fact is available or lost.

## Decisions still open

- Should the first milestone prove a rule for one parameterised guard template
  or cover the selection and binding of every managed setter in a generator?
- Which Python operations and insertion contexts can the first proof cover? What evidence
  is needed to treat helper functions and descriptor dispatch as trusted?
- Can an optional consumer recover enough structure from Astichi today? If an
  interface is needed, which facts must it expose independently of Lean?
- Does a reusable proof reduce total authoring and maintenance effort compared
  with checking each output? Measure proof and adapter work as well as code.

Native Lean state and exception types are a candidate starting point.
[PastaLean](https://github.com/siddhartha-gadgil/PastaLean) and
[Proglib](https://github.com/thomasnormal/proglib) provide useful comparison
points for effects, heap models and Python semantics. Neither is an assumed
dependency. A proof about the entire YIDL generator would additionally have
to cover production selection and correct field-to-group binding for every
valid input.

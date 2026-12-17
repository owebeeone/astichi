# Astichi Lean design

Proposed design · 17 December 2026 · Based on [requirements](AstichiLeanRequirements.md)
accepted [for planning](AstichiLeanRequirements-ReviewCheckpoint.md) in Astichi
`137e832`. See the [implementation plan](AstichiLeanImplementationPlan.md).

**First result sought.** Prove a rule about an open statement fragment, then
show exactly when the rule applies to a real managed setter. The proof should
survive replacing its continuation. A valid counterexample should survive
translation just as faithfully as a correct program.

Only documents are in scope now. The proposed experiment runs outside the
production packages. Astichi, YIDL, Lifecycle and external tools remain
reference-only. Packaging, a new repository, a public API and CI changes
require separate decisions.

## 1. Choose a boundary the evidence can support

Start with an optional consumer that observes authored fragments and composition
operations at their public entry points. Use native Lean 4 definitions and
a small statement language. Keep three artefacts distinct.

| Artefact | Origin | Question it answers |
|---|---|---|
| Contract | Author's claim and independently supplied declaration facts | What must happen, and under what conditions? |
| Composition | Fragments, insertion sites, ordering, bindings and choices | What could the generator assemble? |
| Executable observation | The actual materialised Python AST, resolved bindings and test traces | What did this build produce? |

Never derive the required owner from the key observed in the guard. Never
reconstruct a missing guard from the contract. A mismatch is useful evidence.

The primary proof is about a family of templates. Checking an individual
output is an intermediate test of the link to Python. Claiming correctness
for all generated Python additionally requires proving that the actual
generator always respects the model, or explicitly identifying the remaining
trusted boundary. Passing many example checks cannot discharge that theorem.

## 2. Capture structure before it disappears

Use the existing [composable](../../docs/reference/composable-api.md),
[descriptor](../../docs/reference/descriptor-api.md) and
[assembly](../../docs/reference/assembler-scope.md) interfaces first.

1. At compile time, retain the author's source, Python version, source locations
   and a stable fragment identity. For a supplied composable also inspect
   `describe()` and `emit(provenance=False)`. Treat emitted text as a separate
   view with its own offsets. Preserve unknown syntax and unresolved inputs.
2. At assembly time, record the selected target address, occurrence and
   instance path, payload identity, order, tie position and binding operation.
   Distinguish two uses of the same fragment. Preserve symbolic keys and
   identifier identity across nested insertions. Record actual external
   values only through explicit, typed interpretations. Never execute a
   callback or serialise an arbitrary object to guess its meaning.
3. At closure, use `to_executable_ast()` on the completed composition. Compare
   the resolved Python binding structure, statement order, control transfers,
   helper identities, slots and key lookups with the predicted result.
   Compare names up to renaming only where binding identity is preserved.

A probe on Astichi 1.1.5 exposed a nested block by path after insertion and
materialised the bound group as a literal. The same hole remained addressable
after filling. A list of holes cannot determine which insertions were made.
The [fallback metadata finding](AstichiLeanFindings.md) also shows why
capturing the original fallback and insertion events matters.

For an already assembled fragment lacking history, retain its available
structure and unknowns. Do not invent its open form. If a required fact cannot
be reconstructed, report the affected obligation as unsupported and identify
the smallest missing fact. A future neutral inspection API is an option only
after this test. No dependency on private builder structures is assumed.

## 3. Represent all shapes, assign meaning incrementally

Represent a fragment as a typed tree with references to its lexical binders,
ordered children, source sites, open ports and potential contributions.
Retain dormant fallbacks. Each unknown node retains its original structure
and an explicit unknown effect. Its conservative meaning permits any relevant
outcome. It cannot silently discharge a safety obligation.

| [Shape](../../src/astichi/asttools/shapes.py) | Meaning to preserve | First experiment |
|---|---|---|
| Block | Ordered execution, explicit insertion presence and fallback | Prove the sequence and selection rules |
| Scalar expression | Value, state changes and exceptional exit | Literals, bound reads, scalar equality and recognised guards |
| Positional variadic | Ordered expansion and argument evaluation | Retain structure and order |
| Named variadic | Keyword contributions, evaluation and conflicts | Retain structure and names |
| Parameter | Signature formation, defaults and scope | Distinguish unresolved, empty and populated signatures |
| Elif clause | Ordered tests, selected branch and empty policy | Retain clauses and policy |
| Identifier | Binding, reference resolution and capture | Check identities used by the guard |

An identifier is a binding surface. A function definition is a statement.
Validate the actual placement and cardinality for each shape. An unresolved
required parameter prevents closure. An explicit empty payload contributes
zero parameters. Invalid builds are diagnostics, never proof witnesses.

Select a block fallback **before** simplifying identities. No local insertion
selects the fallback. Any local insertion, including `pass`, discards the
fallback and its nested demands. Recursively expand selected insertions in
Astichi order. Detect unresolved requirements and cyclic expansion rather
than assuming an empty sequence.

## 4. Give composition an executable meaning

Model a statement as a transition from state to an outcome and post-state.
Track normal completion, return with a value and escaping exceptions
separately. Sequence passes the post-state to the next statement on normal
completion only. Prove empty sequence identity, associativity and propagation
of a non-normal outcome across any remaining suffix by induction on the list.
These laws apply after scope resolution and branch selection.

Use a terminating subset for the first interpreter. A full account may use
a relation over traces with divergence. No result within a fuel bound is
inconclusive. Do not equate divergence with a raised exception. Treat
unmodelled loops, suspension, enclosing handlers and `finally` as unsupported
where relevant. An outer handler can swallow the error. A later `yield` can
change the entire setter into a generator.

### Checked example of the proof boundary

This stand-alone Lean 4.37.0 example models one scalar field. The synthetic
lookup counter makes changes to bookkeeping visible. The continuation may
change anything if it runs. The two keys come from different sources.

```lean
inductive Exit where
  | normal | returned (v : Nat) | runtimeError

structure State where
  active : Nat → Bool
  current : Nat
  working : Option Nat
  lookups : Nat

abbrev Step := State → Exit × State

def guardTx (key : Nat) (k : Step) : Step := fun s =>
  let t := { s with lookups := s.lookups + 1 }
  if s.active key then k t else (.runtimeError, t)

def protectedWrite (owner : Nat) (p : Step) : Prop :=
  ∀ s, s.active owner = false →
    (p s).1 = .runtimeError ∧ (p s).2.current = s.current ∧
    (p s).2.working = s.working

theorem guarded (owner key : Nat) (same : key = owner) (k : Step) :
    protectedWrite owner (guardTx key k) := by
  intro s off
  simp [guardTx, same, off]

theorem wrongKey :
    ¬ protectedWrite 0 (guardTx 1 (fun s => (.returned 0, s))) := by
  intro h
  have bad := h ⟨fun i => i == 1, 3, some 5, 0⟩ rfl
  simp [guardTx] at bad
```

Lean checked both theorems from this text. The first used `propext`. The
second also used `Classical.choice` and `Quot.sound`. The equality premise
is an obligation for the binding step. Assuming it without checking the
selected key would hide precisely the error the second theorem exposes.

This model counts lookups, abstracts a return value as a natural number and
assumes a total continuation. It proves an observable result. To establish
that the continuation was never entered, add an entry event to the trace
and prove its absence independently. A continuation could otherwise run and
produce the very same exception and field values.

## 5. Transfer a fragment proof through composition

For a fragment with a hole, prove that interpreting a permitted substitution
has the same observable behaviour as plugging the child's meaning into the
parent's semantic parameter. Quantify over every remaining hole. Induction
over the finite composition tree then permits repeated use of the lemma.

The side conditions are part of the proof. For the first setter they include
a synchronous function, preserved resolution of the state and transaction
helper, no bypass or earlier mutation, and no interception of the escaping
error. Check the whole enclosing function for scope changes even in unreachable
text. A child introducing a local assignment can change an earlier read.
Propagate unmet conditions with the offending insertion path. An arbitrary
continuation is safe only after these conditions have been established.

### From declaration to setter

Use Lifecycle's `ManagedDefaultProperty` as the reference case. Record the
declared field, owning group, expected slots and group map before assembly.
Independently read the actual helper targets and both transaction indices
from the emitted setter. Resolve the indices through its concrete group map.
Check the property registration and slot identities as separate obligations.

The first guard precedes a comparison that can return early. A second check
precedes the working write. Changing only the first key can allow an equal
assignment to return. Changing both can allow a working write. A mismatch
in the second key alone violates wiring even if the first guard still proves
inactive rejection. Give each claim its own verdict.

Initially assume ordinary property dispatch to the identified setter,
a well-formed instance, stable group identities, no concurrent interference
and the specified behaviour of the recognised helper. Model rejection
against the **field projection** of shared state. Creation of the group
manager is allowed. Preserve the current and working slots as observed
through the supported aliases. Do not promise preservation of the whole
heap. An active owner permits additional checks to reject a write.

### From setter to YIDL

Attach fragment assumptions and guarantees to stable source sites. Attach
the managed-field contract independently to the concept or production.
Use external contract data in the experiment so syntax changes can wait.

A generator proof needs four results for every valid input. The selected
production covers the field, each binding and insertion satisfies its
premises, composition preserves the fragment theorem, and materialisation
preserves the model's observable behaviour. Include default paths, ordering,
unreachable-case justifications and a witness for each claimed nonempty
domain. A proof over a superset of possible continuations suffices if all
reachable choices are shown to belong to it.

Thaw, freeze, commit and rollback require separate transition contracts
across methods. Start with immutable elements and authorised conversions.
Deep isolation, custom equality and arbitrary hooks need additional models.

## 6. Evidence and trust

Emit a result per obligation with scope, source path, model and output
identities, assumptions, Lean version, theorem, axiom audit and either proof
evidence, counterexample or first unresolved step. A change of inputs,
bindings, semantics or toolchain invalidates the associated evidence.

Use [the four required outcomes](AstichiLeanRequirements.md#verification-outcomes).
An unsupported reachable case prevents a universal positive result. A checked
in-domain counterexample suffices to disprove it. Distinguish an invalid build
or broken tool invocation from a mathematical counterexample. Neither passes
a mandatory check. Reject proof holes and unapproved axioms.

The Lean kernel checks the model theorem. Source extraction, descriptor
dispatch, helper contracts, external identity, the correspondence checker
and Python execution remain in the trust boundary until independently
justified. Differential tests challenge these assumptions. Report separately
what is proved, what is observed, and what is assumed.

Native Lean suffices for the small guard. [PastaLean](https://github.com/siddhartha-gadgil/PastaLean)
and [Proglib](https://github.com/thomasnormal/proglib) remain useful
references for effects and heap semantics. Neither demonstrated the full
setter path. Reconsider a richer heap model when aliases cannot be represented
by shared slot identity.

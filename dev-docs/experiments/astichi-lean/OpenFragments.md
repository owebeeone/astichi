# Astichi Lean · Open fragments

For record-processing operations, the [record projection](RecordEffects.md)
uses a separate input and result type. The scalar guard rules below apply
only to setter blocks.

**Result.** Lean checked the guard while its transaction index and its statement
hole were both unbound. The same theorem applied after inserting a comparison,
then another open fragment, then two ordered statements. The proof covers
every continuation in the admitted model. The observer checks how each
particular Astichi assembly fits that model.

This is an optional consumer in the [guard experiment](README.md). It changes
no production package, native engine, public API or YIDL syntax. The first
[output experiment](README.md) and [reuse study](Reuse.md) are separate
baselines. They did not generate compositional semantics from open source.

## Reproduce

From the Astichi root with the existing member environments, native build,
sibling Lifecycle checkout and Elan on PATH, run

```sh
cd dev-docs/experiments/astichi-lean
../../../.venv/bin/python -B run_open.py
```

Run only against trusted checkouts. The harness executes generated setters in
fresh copies of the Lifecycle fixture. It needs Lean 4.37.0 and the standard
library. It runs independently of the two earlier experiments.

1. [Open.lean](Open.lean) defines the operations and the contract. A block
   takes a frame of local values and the remaining computation. It can pass
   control to that computation, return or raise with a post-state.
2. [The translator](translate.py) walks each authored Python AST. A required
   statement site becomes a Lean argument of type `Block`. A defaulted site
   takes `Option Block`. A transaction index supplied later takes `Nat`.
   [The observer](open_fragments.py) emits these functions even without a
   contract. Source, locations, demands, bindings and insertions also have a
   structural representation. An uninterpreted effect permits arbitrary
   outcomes and cannot establish a contract.
3. [The contract](open_contract.py) generates proof obligations separately.
   Lean builds and replays `Before.lean` before the assembly process runs.
   Its two examples are a small guarded function and Lifecycle's
   `ManagedDefaultProperty`. Neither uses a completed output as input.
4. Each bind or insertion records another application of fragment functions.
   [The cases](open_cases.py) generate `Composed.lean`, which imports the
   earlier proof. Lean checks the specialisations, compares closed terms
   with translations of the materialised ASTs and checks observed traces.
5. [The runner](run_open.py) audits theorems for axioms and replays compiled
   modules with leanchecker. The allowed axioms are propext, Quot.sound and
   Classical.choice. The local `open-results.json` records both engines,
   obligations, diagnostics, versions, hashes and observations. The two Lean
   files show the last engine run. The report contains both sets of cases.
   Run one instance at a time in a stable checkout. The runner compares
   input hashes before verification and before publishing its results.
   It cannot detect transient edits restored between these observations.

## Use the observer

```python
from open_fragments import Assembly, Fragment

root = Fragment.compile("Root", "astichi_hole(body)")
assembly = Assembly(root)
assembly.add("Root", "body", Fragment.compile("Child", "astichi_hole(inner)"))
print(assembly.open_term())   # inner is still an argument
assembly.add("Child", "inner", Fragment.compile("Leaf", "pass"))
print(assembly.lean())        # all definitions and stages, before materialisation
print(assembly.close())       # Astichi's executable view
```

Use `Fragment.inspect("Root", piece)` for an existing composable. It uses
the public emitted view and descriptors. It records that previous assembly
history is unknown. To observe future insertions, use the assembly methods.
The adapter cannot intercept unrelated calls to Astichi's builder.

The executable part of the example reduces to the following applications.
The generated module also includes structural data and occurrence paths.

```lean
def piece_Root (hole_body : Block) : Block := chain hole_body nop
def piece_Child (hole_inner : Block) : Block := chain hole_inner nop
def piece_Leaf : Block := chain nop nop

def model_stage0 (body : Block) := piece_Root body
def model_stage1 (inner : Block) := piece_Root (chain (piece_Child inner) nop)
def model_stage2 := piece_Root (chain (piece_Child (chain piece_Leaf nop)) nop)
```

For the setter, the open theorem quantifies over any context, owner, index,
optional comparison, field, proposed natural value and initial state. If the
index resolves to the declared owner and that owner is inactive, execution
raises RuntimeError, preserves the current and working values, and records
no continuation entry. A lookup may cache a group manager. When authorised,
execution calls the remaining computation with the post-lookup state.
An immediate return or exception in that computation can still prevent a
write. The contract is deliberately weaker than successful update.

## Check against the original requirements

| [Requirement](../../proposals/AstichiLeanRequirements.md) | Result and limits |
|---|---|
| Represent open fragments without an author claim | Structural representation for all seven shapes. A single fixture binds an identifier and fills block, scalar, positional, named, parameter and elif sites. Lean retains the source and located syntax. Execution of arbitrary argument expressions and branch payloads remains unsupported. |
| No-op, sequence, return and exception | Proven for model blocks by both identity laws, associativity and arbitrary prefix and suffix laws. A bare return uses the existing return token. General Python return values and arbitrary exceptions are outside the subset. |
| Fallback and signature presence | Proven for the generated cases. An absent default raises, pass replaces it, and the discarded nested argument is irrelevant for every value. An unfilled required signature fails closure. Explicit empty and populated parameter payloads give distinct ordered signature data. The payload is retained as source text, with validation delegated to Astichi. |
| Preserve open holes and scope through insertion | Proven guard specialisations at each admitted stage. Occurrence paths, source coordinates, order and tie positions are recorded. A missing export, shadow, yield, unsupported call or handler withholds the assembled execution claim. Checks cover explicit bindings in the supported grammar. No general hygiene theorem is claimed. |
| Attach a fragment contract and a concept requirement | The external guard contract and independent managed-field declaration supply the first example. The concrete group map is checked against the runtime fixture. Deriving every YIDL matcher choice and multi-method policies such as thaw, freeze and rollback remains unsupported. |
| Relate the model to executable output | Lean proves equality between the composed and separately translated flat model on each supported closed case. Both use the same translation rules. The original setter matches the golden AST. Python observations are finite tests. General Python correspondence remains unsupported. |
| Make the claim falsifiable | Lean refutes owner protection on a wrong first key and on two wrong keys. Equal input returns early in the former, a changed input writes without permission in the latter. A direct attempt to reuse the correct proof for the wrong owner fails at the wiring premise. |
| Classify results | Proven denotes a checked theorem. Disproven requires a checked negative witness. An unsuccessful proof without a witness is unproven. Unknown execution semantics are unsupported. Tool or audit failure aborts the run without publishing a success report. The regression harness expects the negative cases and cannot certify all cases simply by exiting successfully. |

## Additional controls from the implementation review

An insertion made before binding retains a premise equating the symbolic
index with the owner in the fixture's identity map. After binding, Lean must
establish that equality. Replacing a fallback removes an index obligation
only if every use of that index is inside discarded code. Lean checks that
the resulting block is independent of the discarded argument.

The observer refuses a function named or bound to RuntimeError after Python
identifier normalisation. It conservatively refuses marker-bearing target
names because removing a marker can change constructor resolution. Other global bindings and dispatch
must meet the assumptions below.

## Evidence and trust boundary

The clean run used CPython 3.14.3 for both Astichi engines with the matrix
disabled and CPython 3.12.12 for Lifecycle execution. Nine shared laws,
four open theorems and 112 generated theorem checks per engine passed.
The 112 include 45 comparisons against Python, five inputs for each of nine
setter variants. The same scenarios ran twice. Seventeen focused observer tests
also passed per engine.

The supported subset covers synchronous invocation, constant conditions,
scalar equality, state lookup, current and working slots, typed external
transaction indices, ordered blocks, pass, bare return and RuntimeError.
Assumptions include ordinary property dispatch and immutable scalar values,
stable groups, no concurrent interference, successful candidate and transaction
ID checks when active, and the specified helper behaviour. An entry trace
records control reaching the continuation. The Python fixture infers a write
from the final working slot and cannot detect a transient write restored before
observation. The translator, scope checks, helper contracts, Python interpreter
and observation code remain trusted. See [engine findings](Findings.md).

The reusable theorem holds over the Lean block domain. Membership of arbitrary
Python fragments in that domain remains a separate obligation. In particular,
the observer currently specialises one field layout, and never infers the full
YIDL production space from the examples.

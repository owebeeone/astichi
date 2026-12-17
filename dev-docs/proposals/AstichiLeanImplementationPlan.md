# Astichi Lean implementation plan

Proposed work · 17 December 2026 · [Design](AstichiLeanDesign.md) ·
[Requirements](AstichiLeanRequirements.md) · [Review record](AstichiLeanRequirements-ReviewCheckpoint.md)

## Decision to make

Can an author prove a guard once, fill its statement hole repeatedly and
rely on the same proof under explicit, checkable assumptions? The first
milestone answers this for a restricted template family. It leaves a separate
question about whether every valid YIDL input produces a member of that family.

This plan authorises no implementation. If approved, start in an isolated
experiment with a Python observer, Lean models and shared fixtures. No changes
to Astichi, its native engine, YIDL, Lifecycle, dependencies or workspace
membership are presumed. Report any missing access before proposing a change.

## Working method

For each phase, first capture the failing case, then implement the smallest
change, refactor and rerun focused and cumulative checks. Use one canonical
fixture per success story. Prefer existing Astichi fixtures as read-only
inputs. Keep custom tests for recognition, diagnostics and counterexamples.
Record the source revision, Python version, active engine, Lean toolchain,
contract and exact fixture inputs with each result.

Start with the installed Lean 4.37.0 and native types. Use a small Lake project
to check theorems, audit `#print axioms` and replay compiled declarations with
`lake env leanchecker`. Declare allowed assumptions independently of generated
files. Keep proof statements under review even when proof terms are generated.
A missing proof, mismatched artefact or failed invocation cannot pass.

## 1. Establish what a consumer can observe

**Inputs.** Use the [descriptor fixtures](../../tests/test_descriptors.py),
[block merges](../../tests/test_build_merge.py), [parameter cases](../../tests/test_parameter_holes.py)
and [assembly scope](../../tests/test_assembler_scope.py). First reproduce
the [fallback discrepancy](AstichiLeanFindings.md) outside the matrix.

**Deliverable.** A small observer and a table mapping each fact to its source
at compile, insertion, binding and materialisation. Capture an open root,
an inserted piece introducing a second hole, and its completed form. Compare
an independently supplied closed composable with the recorded build.

**Exit check.** Account for all seven shapes, including identifier bindings.
Distinguish two uses of a fragment, discarded demands, absent and supplied
empty parameters, equal-order inserts and unknown effects. Verify the actual
order against output. Missing facts must be reported at their source.
If capturing authoring operations suffices only for new builds, delimit that
coverage. If an essential fact is unavailable even there, present a minimal
reproducer and a proposed access boundary before changing any API.

## 2. Establish the composition laws in Lean

**Deliverable.** A small syntax and interpreter for the admitted statements,
plus a separate contract library. Include post-state and a trace of observable
events. Define explicit selection before reducing no-ops. Represent empty,
filled and unresolved sites separately.

**Exit check.** Prove both identity laws, associativity, stopping on return
or escaping exception and preservation of earlier effects for arbitrary
suffixes. Check that an unfilled raising fallback raises, an inserted
`pass` completes normally and two inserts execute in resolved order. Refute
a claim of unconditional rejection across both fallback choices. Discarded
nested demands must impose no obligations. A required unfilled parameter
must remain a closure error.

**Boundary.** These are model results only. Prove laws for the admitted
language. Retain unsupported syntax and its location without assigning it
identity semantics.

## 3. Prove an open transaction guard

**Deliverable.** Generalise the [checked example](AstichiLeanDesign.md#checked-example-of-the-proof-boundary)
to a guard with an arbitrary continuation, group map, field identity, shared
slots and a continuation-entry event. Supply the expected owner from a separate
declaration fixture. Make the lookup contract explicit.

**Exit check.** For any inactive owner and any activity in other groups,
prove the expected error, preservation of both slots and absence of entry.
Include an equal proposed value. For an active owner with all checks passed,
prove entry with the post-lookup state. An always-rejecting guard must fail
that active case. For the inactive case, deliberately bypass the guard and
enter a continuation that immediately raises the expected error without
changing either slot. Compare with the intact guard on the same input.
Both runs must agree on the error and field values. Only the bypassed run
must record entry and therefore fail the no-entry claim.

**Reuse check.** Apply the same theorem to an empty continuation, an equality
shortcut and a nested update. Prove the conditional substitution rule without
inspecting the authorised update when proving rejection. List the remaining
binding and control-flow premises.

## 4. Challenge the link to actual Astichi output

**Deliverable.** Feed a real generated scalar setter and its source template
through the observer. Resolve the two guards, comparison fallback, owning
group, setter registration and field slots. Keep extracted facts and expected
facts separate. Run the real setter in a controlled fixture and compare its
observable trace with the model. Record a correspondence result per engine
and version actually exercised.

| Deliberate change | Required detection |
|---|---|
| Wrong first key, only unrelated group active, equal value | Unexpected normal return |
| Both keys wrong, only unrelated group active, changed value | Unauthorised working write |
| Wrong second key alone | Wiring mismatch even if inactive rejection still holds |
| Change owner mapping while leaving literals intact | Resolved owner mismatch |
| Insert a shadowing binding | Demonstrate preserved binding after hygiene or withhold proof |
| Insert a same-scope `yield` after the guard | Detect generator conversion before applying the continuation lemma |
| Catch and suppress the error | Reject the escaping-error claim or report unsupported context |

For each variant distinguish a proved counterexample, a Python observation
and a refused translation. The first two wrong-key examples require both
observations and checked model witnesses. Run the original alongside them.
Do not count an unsupported original as successful verification.

**Exit check.** The original, including authorised entry, matches the admitted
model. The faulty variants cannot obtain an unjustified pass. Report the
trusted translation steps and any residual per-output checks. If no mapping
survives the tests, stop at model evidence and name the missing correspondence
lemma. Do not infer correctness of the materialiser from trace agreement.

## 5. Decide whether to extend to YIDL

**First milestone report.** Assign exactly one of the four
[verification outcomes](AstichiLeanRequirements.md#verification-outcomes)
to each obligation at a given scope and source site. Check that a proven
model theorem and an unsupported Python correspondence obligation appear
as two separate records. Include unresolved premises, the
smallest failing insertion path and independent witnesses. Classify the
strongest established claim as a model law, template rule, output result or
generator theorem. Show which proofs were reused unchanged. Compare authored
lines, proof repair time and work per new composition against checking each
output directly. Include the fixed cost of the observer and semantic library.

**Separate extension if authorised.** Start with one managed scalar
production and explicitly attach the concept contract. Derive all reachable
choices from YIDL matcher conditions, bindings, overrides, ordering and
fallbacks. Prove that every valid selection discharges the template premises.
Use a valid witness and a missing-branch mutation to challenge coverage.
A finite list of examples is insufficient for unbounded inputs.

Before claiming a generator theorem for executable Python, establish the
link from actual production selection through substitution, hygiene and
materialisation to the stated execution semantics. Otherwise keep that
claim open. Collection conversions, rollback and arbitrary helper behaviour
are later contract families with separate proof obligations.

## Requirements coverage

| Reviewed obligation | Where it is tested |
|---|---|
| Universal representation, unknowns, signatures and nested holes | Phase 1 |
| Identity, sequence, fallback and control transfer | Phase 2 |
| Fragment contracts and preservation under open composition | Phase 3 |
| Materialisation, independent ownership and falsification | Phase 4 |
| Outcomes, diagnostics and reuse | All phases, summarised in phase 5 |
| Universal YIDL selection and cross-method contracts | Explicit follow-on in phase 5 |

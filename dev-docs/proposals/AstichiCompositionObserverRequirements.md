# Observing composition decisions

Implementation scope, 18 December 2026

## Decision under test

Can an optional consumer compose mathematical fragments using the same
binding and insertion decisions as Astichi? The first consumer is Astichi
Lean. The interface belongs to Astichi and carries no Lean types. The user
asked for the operations to stay in step and for unsupported cases to
fail explicitly. A separate interpreter of lexical ownership has repeatedly
disagreed with the stitcher.

After the isolated trial, the user authorized a production observer from
identifier binding, a fix for repeated substitution and parity checks in
Python, native mode and Lean. The editable components are Astichi and
Astichi Lean. YIDL and Lifecycle remain reference-only. No release or
runtime dependency change is required.

The first interface uses an opt-in, single-result observation context.
Identifier bindings are reported as they succeed. The builder carries
occurrence identities into selected insertions. The observer receives
the resolved block layout before hygiene and a separate rename batch
before marker stripping. Only the final comparison sees executable code.
Unsupported build paths must report missing evidence. The detailed
requirements below also guide extension beyond this first supported set.

## Observable behaviour

1. **Opt in per build.** A composable can be reused in two builds with
   different observers. Ordinary builds have no consumer dependency or
   event history. An observer cannot change the operation being observed.
2. **Start with open terms.** Capture a fragment's syntax, its inputs
   and open holes at definition time. Give each insertion instance and
   each occurrence its own identity. Different occurrences may refer to
   the same declaration. Equal spellings alone never establish sharing.
3. **Report resolved operations.** Report the chosen parent and child,
   hole, contribution order, substitutions and unresolved references.
   Include nested placements, reused instances, selection of a default,
   explicit empty contributions and projection context. Keep requested
   edges distinct from actual insertions. Dead branches of the builder
   graph cannot supply evidence. A runtime branch that might never run
   still participates in Python's lexical analysis.
4. **Preserve binding identity.** A resolution links an occurrence to
   its declaration or external input. Renaming changes the emitted name
   while retaining that link. Publish a simultaneous substitution as one
   batch. Swapping two identifiers must never look like two successive
   textual replacements. A later composition can resolve an open use.
   Rebinding an already resolved occurrence requires an explicit new
   derivation that keeps its predecessor.
5. **Apply each operation once.** The consumer transforms its existing
   term, including open arguments. On a missing, unsupported, duplicate,
   conflicting or stale operation it reports the offending build step
   and withholds verification. A failed or cancelled build publishes no
   successful result. A fresh run must work after failure. Reuse of a
   cache entry requires the corresponding decisions or an explicit
   unsupported outcome.
6. **Cross-check at the boundary.** Independently lower the final tree
   and check the composed term against that reference. Use separate
   expected results to detect agreement on wrong behaviour. A rejected
   proof, unsupported input, and a checked counterexample have different
   meanings. Only a checked proof discharges an obligation. Explicit
   rejection is acceptable for unsupported shapes. Silent approximation
   is never acceptable.
7. **Keep both engines accountable.** The same supported construction
   must expose equivalent decisions and executable behaviour in Python
   and native mode. Process-specific identifiers may differ. Compare
   declaration links, order, execution and Lean results. Do not accept a
   fallback as independent evidence for native code it did not exercise.

## First implementation

The [public observation context](../../docs/reference/materialize-and-emit.md#observe-composition)
tracks eager name and parameter substitutions and the realized block
layout for a single result. It checks the identity link on the live and
normalized trees. The [producer tests](../../tests/test_observation.py)
reintroduce the original replay fault before hygiene. The Astichi Lean
consumer has an independent parity fixture in `examples/composition.py`
in its own repo.

The larger requirements still include definition-time events for every
hole kind, fallback selection, empty contributions, and supplier graphs.
Only the surviving block layout is reconstructed here. The consumer
checks individual assemblies. A general proof of the producer remains open.

## First experiment

Use the existing pre-hygiene capture point to try three calls on a private
observer. Open the surviving blocks with identifier arguments, fill their
holes in resolved order, and apply the actual hygiene decisions by
occurrence. Finish by comparing the resulting term with a fresh executable
tree. Test whether the producer can supply enough information even when two
names start with the same spelling. No final tree may supply a missing
operation or value.

This is a test of the last part of the design. Eager substitution and graph
selection precede the capture point. A full implementation needs earlier
hooks in the composable and builder and equivalent support wherever native
assembly erases the structure. The pilot must disclose those gaps.

## Acceptance examples

| Case | Independent expectation |
|---|---|
| Private assignment before an imported read | The inserted variable holds 5. The imported read still sees 22. |
| Explicit sharing | The same read sees 5. |
| Read through an explicit pass only | A competing private writer cannot supply it. |
| Earlier unreachable reader | The import remains accessible as 22. |
| Swap two imports | Inputs 11 and 22 become 22 and 11, also after emission and recompilation. |
| Sibling use of a piece-wide import | The sibling sees 22 or the verifier rejects missing evidence. |
| Genuine underscore attribute, comprehension row, exception handler | Opening preserves executable syntax. |
| Comment-only suite | The generated empty statement stays inside its parent. |
| Duplicate parameter after resolution | Reject before producing an executable or verified result. |
| Missing link, stale update, duplicate operation, unknown operation | Withhold proof and identify the failed step. |
| Altered private binding or omitted write | The independent comparison must fail. |

## Decision after the pilot

Keep the existing composition model if a consumer can reliably observe
actual decisions. If any binding must be inferred from spelling, identify
the precise missing producer decision before expanding the consumer. A
proof of preservation for each operation would be a later, stronger result.
Equality for a finite set of assemblies does not establish that theorem.

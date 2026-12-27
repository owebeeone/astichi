# Materialize and emit

## Observe composition

Start a fresh `astichi.observe(consumer)` context **before** the first
`bind_identifier` or `compile(..., arg_names=...)` call. Supply a consumer
implementing the structural [Observer protocol](../../src/astichi/observation.py).
The consumer can be independent of any proof tool.

```python
import astichi

def observe_pair(consumer):
    with astichi.observe(consumer) as run:
        piece = astichi.compile("return astichi_pass(x), astichi_pass(y)")
        pair = piece.bind_identifier(x="y", y="x")
        return run.finish(pair)
```

The context is local to the current execution context. Unbound templates
can be shared across builds. Each run accepts one completion. Exiting
without calling `finish` discards the session. Consumer failures propagate.
Use a fresh consumer after a failure. Callback trees are detached copies.

| Callback | Evidence available at this point |
|---|---|
| `bind_identifiers(batch)` | The input tree, `batch.requests` and the selected occurrences in `batch.substitutions`. Each origin is an operation number and input AST path. |
| `insert(event)` (optional) | A root or insertion before splicing, with a session-local `serial`, `source`, `target` and `order`. Roots have no target. |
| `select_fallback(event)` (optional) | A defaulted hole just before normalization, including its physical site, enclosing defaults, replacement paths and final selection. |
| `compose(layout)` | Normalized syntax before hygiene, ordered statement placements, input occurrences, insertion events, fallback decisions and supplier sites. |
| `rename(decisions)` | The live lexical choices for those occurrences, including their scope, collision domain, ordinal, binding role and emitted spelling where available. |
| `finish(executable)` | A separate executable for the final comparison. The consumer returns the result to the caller. |

A batch applies its requests simultaneously. An explicit identity request
selects only the occurrences that actually belong to that request. A
substitution's `predecessor` links to an earlier origin of the same
occurrence. Its `supplier` names the operation supplying a forwarded
binding at the insertion edge. A parent can supply the name without
having an earlier occurrence in the child. The two links are independent.

An input's `insertion` is a path of serials, outermost first. Reusing a
saved assembly prefixes its existing paths. Two copies can share a binding
origin while having different owners and different fallback choices.
The path follows the use through renaming. Use `layout.insertions` for
the event history and `layout.inputs` for what actually survived.
Only statement placements reopen blocks in the normalized tree.
Expression, signature and clause splices are already realized there.

A fallback is selected if it has no replacement in its suite and all
enclosing defaults are selected. `layout.fallbacks` includes inactive
nested sites. Each `layout.supplies` entry links a declaration to its
physical owner and the fallback sites guarding it. An input's `forwarding`
lists attempts and whether each applied. If a later build discards the
only source of `cost="price"`, an inserted outer read resumes at `cost`
and can receive a binding from an enclosing owner. Another live source
for that same request on that same owner keeps the forwarding in force.

`layout.supplies` lists declarations only. A read that a request renamed
is not a supply. One edge that fills the same target in two places gives
two insertions with different paths. A later fill of a saved root is
placed under the default it replaces, however often the root was saved.
An insert shell in recompiled source becomes an insertion of the new
observation when its piece is registered in a build.

Each registration of a bound piece in a build is a separate owner, even
when one bound object is registered twice. Nesting that object inside
itself gives the reader two owners in order, innermost first. Their
attempts share a `supplier` and report different `owner` paths.

Session history is local and is never serialized.
Recompiling emitted code starts a fresh observation of the emitted input.
Python and native lowering use the same identifier plan. An overlapping
map uses the common rewrite. For other maps a native overlay can supply
the tree only if its syntax agrees with that plan. Running in native mode
therefore also exercises the shared implementation.

Start observation on the original input. A previous `.materialize()` can
erase the history needed for replay. Such input is refused. An empty
external bind, a supported external substitution or a keep-name change
preserves the links within the session.

The generated AST cache distinguishes the ownership of requests on
saved shells. Two equal pieces of intermediate source can resolve a later
insertion differently. A cached executable has no observation history.
Use the original inputs to obtain evidence.

Missing history for a bound piece, already lowered assembler output,
unrolling and explicit builder supplier wiring raise `ValueError`. The
observer supports selected `ast.Name` and `ast.arg` occurrences. It rejects
changes to definition names, import strings and keyword labels outside
that vocabulary. Ordinary builds need no observer or extra package.

## Inspect binding decisions

Call `binding_snapshot()` on a compiled or built composable **before**
materialization when a consumer needs the solver's actual name choices.
It runs the normal completeness checks. Use `describe()` for open demands.

```python
import astichi

builder = astichi.build()
builder.add.Host(astichi.compile("value = 1\nastichi_hole(body)"))
builder.add.Piece(astichi.compile("value = 2"))
builder.Host.body.add.Piece()
snapshot = builder.build().binding_snapshot()
tree = snapshot.tree
for decision in snapshot.decisions:
    print(decision.path, decision.source_name, decision.emitted_name)
```

Paths are tuples of AST field names and zero-based list indices starting
at the returned module. `tree` returns a fresh executable copy. `template`
returns a separate copy with the same structural substitutions, before
lexical renaming. **Never execute the template.** Each decision records
the name entering hygiene after boundary substitution, its scope and
collision domain, and the final spelling. A generated name with no
surviving lexical occurrence has no source identity. The final name
is still known. Class and function declaration strings and attribute
labels are outside the name and argument record set.

`statements` associates each surviving statement with its ordered ancestry
of block insertions. A block carries its target and an occurrence number
local to this snapshot. Expression, parameter and clause insertions are
already realized. These records describe one assembly. Request a fresh
snapshot after changing the composition. Already lowered assembler
results cannot recover these decisions and raise `ValueError`. Normal
execution and serialization do not request or persist this information.

## `materialize()`

**`materialize()`** validates a `Composable` and produces a **closed** value for
a chosen **runnable / emittable** target (expression, `def`, class body, module
fragment, …—per product API).

It **requires**:

- every **mandatory** demand port satisfied for that target  
- **valid lexical hygiene** (`IdentifierHygieneRequirements.md`)  
- **legal** shape for the target  

On violation it **raises**; it never returns a value that violates the contract.
A required hole must be filled at its own insertion site. Filling a nested
hole of the same name does not satisfy it.

Native compilation can defer parsing the Python AST. Materialization resolves
the deferred template before using AST-based paths; its private placeholder is
never final output. Use `to_executable_ast()` to obtain a runnable AST, including
for empty resources, rather than inspecting the internal compile-time tree.

During materialization Astichi also consumes executable-only markers. Managed
`astichi_pyimport(...)` statements become ordinary Python imports at module
head, after a module docstring and after ordinary `from __future__ import ...`
statements. No `astichi_pyimport(...)` call survives final materialized output.
`astichi_comment(...)` statements are also stripped from executable
materialized output; marker-only non-module suites receive `pass`.

Defaulted block holes are selected at materialization time. A
`with astichi_hole(name) as astichi_fallback:` site lowers to its fallback suite
when no local insert shell targets `name`; if builder inserts target that site,
the insert payload replaces the whole `with` statement and the fallback suite is
discarded.

## `emit(*, provenance: bool = True) -> str`

Renders **source text** for debugging, tests, inspection, or downstream codegen.

| `provenance` | Behavior |
|--------------|----------|
| `True` (default) | Emit body, then append one trailing comment of the form **`# astichi-provenance: ...`**. The payload is used only for AST/provenance restoration. |
| `False` | Emit without the provenance tail. |

**Semantics of the tail:** holes, binds, inserts, exports, and related meaning
are always recovered by **reparsing** the emitted Python before the tail. The
payload is **not** a second source of truth for markers.

### Edited files

If a user edits emitted source so the AST **no longer matches** the payload,
provenance restoration **fails**. Removing the trailing
**`# astichi-provenance: ...`** comment drops back to the edited source as the
authoritative version.

## Provenance helpers

`astichi.emit` exposes the current round-trip helpers used by the test suite:

- `extract_provenance(source)`
- `verify_round_trip(source)`
- `encode_provenance(tree)` / `decode_provenance(payload)`
- `RoundTripError`

## Marker-bearing emission

Astichi **may** emit source that still contains **markers** at boundary sites so
that **`compile`** can reconstruct a `Composable`. Whether a given emission is
full Python or skeleton is a **documented policy** of the emit mode.

Pre-materialized emission preserves source-visible markers, including
`astichi_pyimport(...)` and defaulted block-hole `with` markers, for round-trip.
Final materialized emission strips or realizes those markers into executable
Python.

## `emit_commented() -> str`

Renders final Python source with `astichi_comment("...")` statements converted
to real `#` comments. This is a peer operation to `materialize()`, not a mode
of ordinary `emit()`: it runs materialization with comment preservation enabled,
renders the preserved comment markers, and returns plain source with no
provenance trailer.

Only exact `{__file__}` and `{__line__}` substrings in comment payloads are
expanded. Other brace text is emitted literally.

## See also

- [Composable API](composable-api.md)
- [Compile API](compile-api.md)
- [Marker: astichi_comment](marker-comment.md)
- [Marker: astichi_pyimport](marker-pyimport.md)

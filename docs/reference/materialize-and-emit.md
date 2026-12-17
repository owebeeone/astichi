# Materialize and emit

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

# Compiled templates

The experimental `1.1.4.dev0` Python artifact path stores complete, unresolved
templates as build data. It is separate from emitted-source provenance and the
final executable AST cache. Edited emitted source remains authoritative.

P1 supports an explicitly selected Python backend on CPython 3.12–3.14. Set
`ASTICHI_LOWER_ENGINE=python` before these calls. Native artifact restoration is
not implemented or advertised in this checkpoint; selecting native fails with
`CompiledTemplateBackendError` instead of switching backends or parsing source.

```python
import os
os.environ["ASTICHI_LOWER_ENGINE"] = "python"

import astichi

template = astichi.compile(
    "astichi_bind_external(value)\nvalue",
    file_name="templates/value.py",
)
artifact = astichi.export_compiled_template(template)
first = astichi.load_compiled_template(artifact)
second = astichi.load_compiled_template(artifact)
first_ast = first.bind(value=[1, 2]).to_executable_ast()
second_ast = second.bind(value=3).to_executable_ast()
```

Each load owns a fresh AST, semantic references and lower engine. Binding or
keeping names on one branch does not change another branch or the artifact.
Artifacts contain no native handles, callback objects, user classes or completed
runtime values. Export rejects materialized or externally specialized templates.
Identifier bindings and keep names are preserved.

`compile_ast(tree, /, *, file_name="<astichi-ast>", line_number=1, offset=0,
arg_names=None, keep_names=None, source_kind=AUTHORED_SOURCE)` is the structural
frontend. Import `AUTHORED_SOURCE`/`SourceKind` from `astichi.frontend`. It clones
an exact `ast.Module`, validates the same marker surfaces as source compilation
and registers structurally. It accepts context-neutral contribution fragments,
including `return`, `break`, `yield`, `await` and `nonlocal`; their enclosing
execution context is resolved through composition. Field shapes, identifier
spellings and Load/Store/Delete placements still validate. The supplied source
coordinates are preserved; origin line/offset do not add source ghost padding.
Missing generated locations are filled only on the owned clone.

The closed v1 syntax/semantic codec uses canonical UTF-8 JSON, exact scalar
representations, stable node references and integrity digests. Logical origins
are virtual names or repository-relative resource keys. Limits are 64 MiB,
100,000 syntax nodes, 100,000 semantic records and depth 512; external binding
keeps its separate existing depth/type policy. Preflight rejects custom objects,
cycles and shared non-singleton syntax references before cloning. Newer meaningful
type-parameter defaults and 3.14 template-string syntax are outside common v1.

These are trusted packaged build artifacts, not an untrusted interchange sandbox.
Corruption and unsupported formats raise `CompiledTemplateFormatError` or
`CompiledTemplateCompatibilityError`. The error base is `CompiledTemplateError`.
No source fallback occurs. Cancellation is propagated. Regenerate artifacts when
their source, schema or surface bundle changes. The complete cross-minor and
installed native matrix belongs to later prerequisite checkpoints.

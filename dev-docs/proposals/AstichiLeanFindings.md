# Astichi Lean feasibility findings

## F1. Defaulted block metadata differs between execution modes

**Confirmed local discrepancy, 17 December 2026.** Astichi 1.1.5 at
`137e832`, CPython 3.14.3 on Apple Silicon, existing local native build.
The [descriptor test](../../tests/test_descriptors.py) expects
`has_default` to be true for a defaulted block. The following read-only
probe gave different answers with the matrix disabled.

```python
import ast
import astichi

piece = astichi.compile("""
def validate():
    with astichi_hole(validate_body) as astichi_fallback:
        return True
""")
print(piece.describe().single_hole_named("validate_body").has_default)
print(ast.unparse(piece.to_executable_ast()))
```

Run a fresh interpreter per row, setting `ASTICHI_LOWER_ENGINE` and
`ASTICHI_LOWER_ENGINE_MATRIX` before import. Every row emitted a function
whose body was `return True`.

| Engine | Matrix 0 | Matrix 1 |
|---|---|---|
| python | True | True |
| native | False | True |
| auto | False | True |

Both matrix variants of
`test_describe_exposes_defaulted_block_hole_state` passed. The
[pytest fixture](../../tests/conftest.py) enables the matrix. The
[native compile path](../../src/astichi/lower_engine/native_hot_path_compile.py)
distinguishes these modes. This observation does not isolate the cause or
establish which other builds are affected.

**Impact.** A model relying solely on that flag could omit an executable
fallback. The authored template and emitted marker-bearing source retained
the fallback in the probe. The proposed experiment can capture it there and
report disagreement. This does not block the experiment. It blocks treating
the flag alone as authoritative in the affected configuration.

**Separate follow-up.** Reproduce with a fresh matching native build in a
non-matrix subprocess, compare descriptor construction across engines and
add a focused parity regression if confirmed. No engine or test changes are
authorised by this finding.

## F2. Direct executable AST disagrees with the emitted lambda

**Confirmed on the standalone path.** At Astichi revision `2cd743b`,
with CPython 3.14.3 and the Python lower engine, a standalone record
sort produced different results through two public paths. The same
discrepancy occurred in the YIDL validation environment.

```python
import ast
from types import SimpleNamespace
import astichi

piece = astichi.compile(
    "people = sorted(ctx.records(Users), key=lambda item: item.rank)",
    keep_names=("sorted", "Users", "ctx"),
)
for tree in (ast.parse(piece.emit(provenance=False)), piece.to_executable_ast()):
    ctx = SimpleNamespace(records=lambda _: [
        SimpleNamespace(rank=2), SimpleNamespace(rank=1)
    ])
    env = {"Users": "Users", "ctx": ctx}
    exec(compile(tree, "sort-example", "exec"), env)
    print([person.rank for person in env["people"]])
```

The emitted version returned `[1, 2]`. The executable AST changed the name
read in the lambda body while leaving its formal parameter unchanged.
It raised `NameError` on the first key lookup.

**Impact and scope.** This blocks using the input projection to certify
that standalone executable AST. YIDL's actual emitted operation retained
the original parameter and references. The validation adapter checks that
the entire operation matches the composable tree before applying the proof.
The discrepancy therefore did not block that path.

**Separate follow-up.** Compare binder and use-site renaming during
standalone materialization and add a parity fixture exercising the lambda.
The Lean experiment leaves the production engines unchanged.

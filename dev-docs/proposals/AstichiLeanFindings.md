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

"""Run established canonical cases through independent artifact resources."""

from __future__ import annotations

import builtins
from pathlib import Path
import os
import runpy
import sys

os.environ["ASTICHI_LOWER_ENGINE"] = "python"
import astichi

original_compile = astichi.compile
python_compile = builtins.compile
fragment_calls = 0
resources = 0


def protected_compile(source, filename, *args, **kwargs):
    global fragment_calls
    if isinstance(source, (str, bytes, bytearray)):
        # A first-use import is permitted only for the exact on-disk static
        # module. No fragment parser/cache warm-up is admitted by this rule.
        path = Path(filename)
        actual = bytes(source) if not isinstance(source, str) else source.encode()
        if not (path.is_absolute() and path.is_file() and path.suffix == ".py" and path.read_bytes() == actual):
            fragment_calls += 1
            raise AssertionError("source fragment compiled during first/second artifact load")
    return python_compile(source, filename, *args, **kwargs)


def artifact_compile(source, *args, **kwargs):
    global resources
    original = original_compile(source, *args, **kwargs)
    payload = astichi.export_compiled_template(original)
    builtins.compile = protected_compile
    try:
        restored = astichi.load_compiled_template(payload)
        second = astichi.load_compiled_template(payload)
    finally:
        builtins.compile = python_compile
    assert restored.tree is not second.tree
    assert restored._lower_template.engine is not second._lower_template.engine
    assert restored.emit(provenance=False) == original.emit(provenance=False)
    resources += 1
    return restored


case, pre, materialized = sys.argv[1:]
sys.path.insert(0, str(Path(case).parent))
sys.argv = [case, pre, materialized]
astichi.compile = artifact_compile
try:
    runpy.run_path(case, run_name="__main__")
except SystemExit as error:
    if error.code not in (None, 0):
        raise
assert resources > 0
assert fragment_calls == 0
print(f"artifact resources={resources}; first/second-load source fragment calls={fragment_calls}")

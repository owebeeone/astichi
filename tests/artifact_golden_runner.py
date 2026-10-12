"""Run established canonical cases through independent artifact resources."""

from __future__ import annotations

import builtins
from contextlib import contextmanager
from pathlib import Path
import os
import runpy
import sys

producer = os.environ.get("ARTIFACT_PRODUCER", "python")
consumer = os.environ.get("ARTIFACT_CONSUMER", "python")
os.environ["ASTICHI_LOWER_ENGINE"] = producer
os.environ["ASTICHI_LOWER_ENGINE_MATRIX"] = "1"
import astichi

original_compile = astichi.compile
python_compile = builtins.compile
fragment_calls = 0
resources = 0
from astichi.lower_engine.native import load_native_extension
native = load_native_extension(required=True)
protected_parser_baseline = None


def check_native_parser():
    if protected_parser_baseline is not None:
        assert native.parser_entry_count() == protected_parser_baseline, "native source parser entered during artifact resource use"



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
    global resources, protected_parser_baseline
    check_native_parser()
    builtins.compile = python_compile
    os.environ["ASTICHI_LOWER_ENGINE"] = producer
    original = original_compile(source, *args, **kwargs)
    payload = astichi.export_compiled_template(original)
    os.environ["ASTICHI_LOWER_ENGINE"] = consumer
    protected_parser_baseline = native.parser_entry_count()
    builtins.compile = protected_compile
    try:
        restored = astichi.load_compiled_template(payload)
        second = astichi.load_compiled_template(payload)
    except BaseException:
        builtins.compile = python_compile
        raise
    assert restored._lower_template.backend == consumer
    assert restored.tree is not second.tree
    assert restored._lower_template.engine is not second._lower_template.engine
    assert restored.emit(provenance=False) == original.emit(provenance=False)
    resources += 1
    check_native_parser()
    return restored


case, pre, materialized = sys.argv[1:]
sys.path.insert(0, str(Path(case).parent))
# The canonical oracle intentionally executes rendered output after generation.
# Close the protected interval at that explicit phase boundary, with counters
# checked first; no filename whitelist or runtime helper escape is added.
import support.golden_case as golden_case
original_run_case = golden_case.run_case


@contextmanager
def source_oracle_boundary():
    """Bracket deliberate source authority/execution checks, never generation."""
    global protected_parser_baseline
    check_native_parser()
    protected_before = protected_parser_baseline is not None
    protected_parser_baseline = None
    builtins.compile = python_compile
    try:
        yield
    finally:
        # A resource created inside an oracle restores its own protection after
        # loading. Check that generation interval before closing the oracle.
        check_native_parser()
        if protected_before or protected_parser_baseline is not None:
            protected_parser_baseline = native.parser_entry_count()
            builtins.compile = protected_compile


def artifact_run_case(case_name, build_case, validate=None, *args, **kwargs):
    def oracle(*values):
        with source_oracle_boundary():
            return validate(*values)
    return original_run_case(case_name, build_case, oracle if validate is not None else None, *args, **kwargs)


# Source round-trip verification is an explicit authoring oracle and intentionally
# parses its supplied source. The commented renderer remains inside protection.
import astichi.emit as emit_api
original_verify_round_trip = emit_api.verify_round_trip


def oracle_verify_round_trip(*args, **kwargs):
    with source_oracle_boundary():
        return original_verify_round_trip(*args, **kwargs)


emit_api.verify_round_trip = oracle_verify_round_trip


golden_case.run_case = artifact_run_case
sys.argv = [case, pre, materialized]
astichi.compile = artifact_compile
try:
    runpy.run_path(case, run_name="__main__")
except SystemExit as error:
    if error.code not in (None, 0):
        raise
check_native_parser()
assert resources > 0
assert fragment_calls == 0
print(f"backend pair={producer}->{consumer}; native source parser calls=0; artifact resources={resources}; first/second-load source fragment calls={fragment_calls}")

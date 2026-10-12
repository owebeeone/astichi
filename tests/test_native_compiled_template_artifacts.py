"""Native artifact boundary ownership, parser accounting and diagnostics."""
from __future__ import annotations

import ast
from copy import deepcopy
import sys

import pytest

import astichi
from astichi.lower_engine.native import load_native_extension


@pytest.fixture(autouse=True)
def _astichi_lower_engine_matrix(monkeypatch):
    if sys.version_info[:2] not in ((3, 12), (3, 13), (3, 14)):
        pytest.skip("compiled-template v1 supports CPython 3.12–3.14")
    monkeypatch.setenv("ASTICHI_LOWER_ENGINE", "native-rust")
    monkeypatch.setenv("ASTICHI_LOWER_ENGINE_MATRIX", "1")


def _native():
    module = load_native_extension(required=True)
    # A working baseline establishes that the extension is correctly loaded;
    # missing new restoration/accounting surfaces are behavioral REDs.
    assert module.self_test()
    assert astichi.compile("1").to_executable_ast().body
    return module


def test_complete_native_restoration_and_parser_free_operations(monkeypatch):
    module = _native()
    monkeypatch.setenv("ASTICHI_LOWER_ENGINE", "python")
    template = astichi.compile("astichi_bind_external(value)\nvalue", file_name="templates/value.py")
    payload = astichi.export_compiled_template(template)
    tree = ast.parse("astichi_bind_external(value)\nvalue")
    monkeypatch.setenv("ASTICHI_LOWER_ENGINE", "native-rust")
    counter = getattr(module, "parser_entry_count", None)
    assert callable(counter), "missing actual native parser-entry accounting"
    before = counter()
    first = astichi.load_compiled_template(payload)
    assert first._lower_template.backend == "native-rust"
    second = astichi.load_compiled_template(payload)
    structural = astichi.compile_ast(tree, file_name="templates/structural.py")
    for piece in (first, second, structural, deepcopy(first)):
        branch = piece.bind(value=[1, {"two": (2, 3)}]).with_keep_names("pinned")
        branch.to_executable_ast()
    assert counter() == before
    assert first.tree is not second.tree
    assert first._lower_template.engine is not second._lower_template.engine


@pytest.mark.parametrize("field", ("constant", "nested_tuple", "kind", "type_comment", "origin"))
def test_native_unrepresentable_fields_reject_with_path(field, monkeypatch):
    _native()
    monkeypatch.setenv("ASTICHI_LOWER_ENGINE", "python")
    value = chr(0xd800)
    tree = ast.parse("x=1")
    origin = "templates/probe.py"
    if field == "constant":
        tree.body[0].value.value = frozenset((1, 2))
    elif field == "nested_tuple":
        tree.body[0].value.value = (1, (value,))
    elif field == "kind":
        tree.body[0].value.kind = value
    elif field == "type_comment":
        tree.body[0].type_comment = value
    else:
        origin = "templates/" + value + ".py"
    artifact = astichi.export_compiled_template(astichi.compile_ast(tree, file_name=origin))
    monkeypatch.setenv("ASTICHI_LOWER_ENGINE", "native-rust")
    with pytest.raises(astichi.CompiledTemplateBackendError, match=r"(syntax\.nodes\[|semantic\.origin)"):
        astichi.load_compiled_template(artifact)


def test_native_snapshot_retains_all_syntax_metadata(monkeypatch):
    module = _native()
    monkeypatch.setenv("ASTICHI_LOWER_ENGINE", "python")
    piece = astichi.compile("x = (x + 1) == (x + 2) and True", file_name="templates/operators.py")
    from astichi.artifacts.codec import SyntaxEncoder
    from astichi.lower_engine.facade import ensure_current_native_surface_bundle
    from astichi.artifacts.native_bridge import ArtifactTemplateBinding
    from astichi.artifacts.codec import canonical_json
    source_singletons = [node for node in ast.walk(piece.tree) if isinstance(node, (ast.operator, ast.expr_context, ast.boolop, ast.cmpop))]
    assert source_singletons and all(vars(node).get("_astichi_src_file") == "templates/operators.py" for node in source_singletons)
    expected = SyntaxEncoder(piece.tree).snapshot()
    artifact = ArtifactTemplateBinding(canonical_json(expected),
        canonical_json(piece._lower_template.package_v2.snapshot()), piece.origin)
    engine = module.engine_create()
    try:
        ensure_current_native_surface_bundle(module=module, engine_handle=engine)
        handle = artifact.register(module, engine)
        snapshot = module.template_artifact_snapshot(engine, handle)
        assert snapshot["syntax"] == expected
        singleton_rows = [row for row in snapshot["syntax"]["nodes"] if row["kind"] in ("Store", "And", "Add", "Eq")]
        assert singleton_rows
        assert all(row["attributes"].get("_astichi_src_file") == "templates/operators.py" for row in singleton_rows)
    finally:
        module.engine_close(engine)


@pytest.mark.parametrize("shape", ("cycle_package", "cycle_origin", "custom_key", "custom_value", "oversize", "changed_marker", "unused_strings", "unused_paths"))
def test_direct_native_abi_preflight_and_no_partial_registration(shape, monkeypatch):
    import json
    module = _native()
    monkeypatch.setenv("ASTICHI_LOWER_ENGINE", "python")
    piece = astichi.compile("astichi_bind_external(value)\nvalue", file_name="templates/raw.py")
    from astichi.artifacts.codec import SyntaxEncoder
    from astichi.lower_engine.facade import ensure_current_native_surface_bundle
    syntax = SyntaxEncoder(piece.tree).snapshot()
    package = json.loads(json.dumps(piece._lower_template.package_v2.snapshot()))
    origin = {"file_name": "templates/raw.py", "line_number": 1, "offset": 0}
    clean_package, clean_origin = deepcopy(package), dict(origin)
    class Hook:
        def __str__(self):
            pytest.fail("custom ABI string conversion ran")
        def __deepcopy__(self, memo):
            pytest.fail("custom ABI copying ran")
    if shape == "cycle_package":
        package["extra"] = package
    elif shape == "cycle_origin":
        origin["extra"] = origin
    elif shape == "custom_key":
        package[Hook()] = "x"
    elif shape == "custom_value":
        origin["extra"] = Hook()
    elif shape == "oversize":
        from astichi.artifacts import schema
        monkeypatch.setattr(schema, "MAX_ARTIFACT_BYTES", 4096)
        origin["file_name"] = "x" * 5000
    elif shape == "unused_strings":
        package["string_table"].append("unused-probe-entry")
    elif shape == "unused_paths":
        package["ast_path_table"].append("unused-probe-entry")
    else:
        package["markers"][0]["source_name"] = "astichi_export"
    engine = module.engine_create()
    try:
        ensure_current_native_surface_bundle(module=module, engine_handle=engine)
        before = module.parser_entry_count()
        with pytest.raises((astichi.CompiledTemplateFormatError, ValueError)):
            module.register_template_artifact(engine, syntax, package, origin)
        assert module.parser_entry_count() == before
        if shape == "oversize":
            monkeypatch.undo()
        handle = module.register_template_artifact(engine, syntax, clean_package, clean_origin)
        workspace = module.materialization_workspace_create(engine, handle)
        assert module.materialization_workspace_snapshot(engine, workspace)["template_id"] == 0
    finally:
        module.engine_close(engine)

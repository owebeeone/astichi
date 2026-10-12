"""Artifact boundary failures and ownership; success output lives in goldens."""

from __future__ import annotations

import ast
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import sys

import pytest

import astichi


@pytest.fixture(autouse=True)
def _astichi_lower_engine_matrix(monkeypatch, request):
    monkeypatch.setenv("ASTICHI_LOWER_ENGINE", "python")
    if sys.version_info[:2] not in ((3, 12), (3, 13), (3, 14)) and request.node.name != "test_unsupported_minor_rejected":
        pytest.skip("compiled-template v1 intentionally supports CPython 3.12–3.14 only")


def api(name):
    # Importing the existing package and compiling a baseline succeeds before
    # the missing feature assertion: a setup/import failure is not our RED.
    assert astichi.compile("x = 1").tree.body
    value = getattr(astichi, name, None)
    assert callable(value), f"missing public compiled-template capability: {name}"
    return value


def artifact():
    return api("export_compiled_template")(
        astichi.compile("astichi_bind_external(value)\nvalue", file_name="templates/value.py")
    )


def resign(raw):
    body = raw["body"]
    body["syntax_digest"] = hashlib.sha256(
        json.dumps(body["syntax"], sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()
    ).hexdigest()
    raw["sha256"] = hashlib.sha256(
        json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()
    ).hexdigest()
    return json.dumps(raw, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def test_public_capabilities():
    for name in ("export_compiled_template", "load_compiled_template", "compile_ast"):
        api(name)


def test_parser_free_load_bind_copy_and_hygiene(monkeypatch):
    payload = artifact()
    tree = ast.parse("astichi_bind_external(value)\nvalue")
    loader, compiler = api("load_compiled_template"), api("compile_ast")
    def forbidden(*args, **kwargs):
        raise AssertionError("resource runtime parsed a source fragment")
    with monkeypatch.context() as guard:
        guard.setattr(ast, "parse", forbidden)
        first = loader(payload)
        second = loader(payload)
        structural = compiler(tree, file_name="templates/structural.py")
        first.bind(value=[1, {"two": 2}]).with_keep_names("pinned").to_executable_ast()
        second.bind(value=3).to_executable_ast()
        structural.bind(value=4).to_executable_ast()
        from astichi.hygiene import rewrite_hygienically
        rewrite_hygienically(first, mode="permissive")
    assert first.tree is not second.tree
    assert first.markers[0].node is not second.markers[0].node
    assert first._lower_template.engine is not second._lower_template.engine


@pytest.mark.parametrize("mutation,match", [
    (lambda tree: tree.body.append(tree.body[0]), "shared"),
    (lambda tree: setattr(tree.body[0], "value", tree), "cycle"),
    (lambda tree: setattr(tree, "surprise", object()), "attribute"),
    (lambda tree: setattr(tree.body[0], "lineno", -1), "location"),
    (lambda tree: delattr(tree.body[0], "value"), "field"),
])
def test_structural_preflight(mutation, match):
    compiler = api("compile_ast")
    tree = ast.parse("1")
    mutation(tree)
    with pytest.raises(astichi.CompiledTemplateFormatError, match=match):
        compiler(tree)


def test_custom_ast_hooks_never_run():
    compiler = api("compile_ast")
    class CustomModule(ast.Module):
        def __deepcopy__(self, memo):
            pytest.fail("custom copy hook ran")
        def __getattribute__(self, name):
            if name not in ("__class__",):
                pytest.fail("custom attribute hook ran")
            return super().__getattribute__(name)
    with pytest.raises(astichi.CompiledTemplateFormatError, match="node"):
        compiler(CustomModule())


def test_depth_preflight_before_clone():
    compiler = api("compile_ast")
    value = ast.Constant(value=1)
    for _ in range(520):
        value = ast.UnaryOp(op=ast.UAdd(), operand=value)
    tree = ast.Module(body=[ast.Expr(value=value)], type_ignores=[])
    ast.fix_missing_locations(tree)
    with pytest.raises(astichi.CompiledTemplateFormatError, match="depth"):
        compiler(tree)


@pytest.mark.parametrize("state", ["materialized", "external", "custom"])
def test_unsupported_export_state(state):
    exporter = api("export_compiled_template")
    piece = astichi.compile("1")
    if state == "materialized":
        piece = piece.materialize()
    elif state == "external":
        piece = astichi.compile("astichi_bind_external(x)\nx").bind(x=2)
    else:
        piece = object()
    with pytest.raises(astichi.CompiledTemplateFormatError):
        exporter(piece)


@pytest.mark.parametrize("mutation,match", [
    (lambda raw: raw["body"].update(codec=999), "codec"),
    (lambda raw: raw["body"].update(extra=True), "fields"),
    (lambda raw: raw["body"]["syntax"]["nodes"][0].update(kind="CustomModule"), "node"),
    (lambda raw: raw["body"].update(surface_signature="stale"), "surface"),
])
def test_corrupt_schema_rejected_before_registration(mutation, match):
    payload = artifact()
    loader = api("load_compiled_template")
    raw = json.loads(payload)
    mutation(raw)
    with pytest.raises(astichi.CompiledTemplateError, match=match):
        loader(resign(raw))


def test_duplicate_json_keys_and_digest():
    loader = api("load_compiled_template")
    with pytest.raises(astichi.CompiledTemplateFormatError, match="duplicate"):
        loader(b'{"body":{},"body":{}}')
    raw = json.loads(artifact())
    raw["sha256"] = "0" * 64
    with pytest.raises(astichi.CompiledTemplateFormatError, match="digest"):
        loader(json.dumps(raw).encode())


def test_backend_never_falls_back(monkeypatch):
    payload = artifact()
    loader, compiler = api("load_compiled_template"), api("compile_ast")
    tree = ast.parse("1")
    from astichi.lower_engine import native
    from types import SimpleNamespace
    monkeypatch.setattr(native, "select_lower_engine", lambda: SimpleNamespace(
        selected_engine="native-rust", requested_engine="native-rust"))
    monkeypatch.setattr(native, "native_capabilities", lambda: {"engine_features": ()})
    for call, value in ((loader, payload), (compiler, tree)):
        with pytest.raises(astichi.CompiledTemplateBackendError, match="native-rust"):
            call(value)


def test_logical_paths_only_but_literals_are_unrestricted():
    compiler = api("compile_ast")
    with pytest.raises(astichi.CompiledTemplateFormatError, match="logical"):
        compiler(ast.parse("1"), file_name=str(Path.cwd() / "template.py"))
    compiler(ast.Module(body=[ast.Expr(value=ast.Constant(value=str(Path.cwd() / "user-data")))],
                       type_ignores=[]), file_name="templates/literal.py")


def test_semantic_mismatch_rejected():
    loader = api("load_compiled_template")
    raw = json.loads(artifact())
    raw["body"]["semantic"]["keep_names"] = ["changed"]
    with pytest.raises(astichi.CompiledTemplateFormatError, match="semantic"):
        loader(resign(raw))


@pytest.mark.parametrize("source", ["return 1", "break", "continue", "yield 1", "nonlocal x", "await x"])
def test_structural_frontend_accepts_context_neutral_fragments(source):
    original = astichi.compile(source)
    structural = api("compile_ast")(ast.parse(source))
    assert ast.dump(structural.tree) == ast.dump(original.tree)


@pytest.mark.parametrize("source,mutation", [
    ("x = 1", lambda tree: setattr(tree.body[0], "targets", "wrong")),
    ("x = 1", lambda tree: setattr(tree.body[0].targets[0], "ctx", ast.Load())),
    ("x", lambda tree: setattr(tree.body[0].value, "ctx", ast.Add())),
    ("1", lambda tree: setattr(tree.body[0].value, "value", ast.Name(id="x", ctx=ast.Load()))),
    ("x", lambda tree: setattr(tree.body[0].value, "id", "not an identifier")),
])
def test_structural_field_context_checks_remain_strict(source, mutation):
    tree = ast.parse(source)
    mutation(tree)
    with pytest.raises(astichi.CompiledTemplateFormatError, match="field|context|constant"):
        api("compile_ast")(tree)


def test_builder_preserves_structural_policy(monkeypatch):
    piece = api("load_compiled_template")(api("export_compiled_template")(astichi.compile("1")))
    builder = astichi.build()
    builder.add.Root(piece)
    combined = builder.build()
    from astichi.lower_engine import native
    from types import SimpleNamespace
    monkeypatch.setattr(native, "select_lower_engine", lambda: SimpleNamespace(selected_engine="native-rust"))
    monkeypatch.setattr(native, "native_capabilities", lambda: {"engine_features": ()})
    with pytest.raises(astichi.CompiledTemplateBackendError, match="native-rust"):
        combined.to_executable_ast()


def test_foreign_origin_rejected_before_hooks():
    class ForeignOrigin:
        def __getattribute__(self, name):
            raise AssertionError("foreign origin hook executed")
    piece = replace(astichi.compile("1"), origin=ForeignOrigin())
    with pytest.raises(astichi.CompiledTemplateFormatError):
        api("export_compiled_template")(piece)


def test_nested_custom_ast_metaclass_hooks_never_run():
    class ForeignMeta(type):
        def __hash__(self):
            raise AssertionError("foreign metaclass hash executed")
        def __eq__(self, other):
            raise AssertionError("foreign metaclass equality executed")
    class ForeignExpr(ast.Expr, metaclass=ForeignMeta):
        pass
    tree = ast.Module(body=[ForeignExpr(value=ast.Constant(value=1))], type_ignores=[])
    with pytest.raises(astichi.CompiledTemplateFormatError):
        api("compile_ast")(tree)


def test_big_integer_codec_does_not_change_process_digit_limit():
    value = 10 ** 5000 + 17
    limit = sys.get_int_max_str_digits()
    tree = ast.Module(body=[ast.Expr(value=ast.Constant(value=value))], type_ignores=[])
    piece = api("compile_ast")(tree)
    restored = api("load_compiled_template")(api("export_compiled_template")(piece))
    assert restored.tree.body[0].value.value == value
    assert sys.get_int_max_str_digits() == limit


def test_aggregate_scalar_budget_before_clone(monkeypatch):
    from astichi.artifacts import codec
    from astichi import asttools
    monkeypatch.setattr(codec, "MAX_ARTIFACT_BYTES", 2000)
    def forbidden(tree):
        raise AssertionError("oversized graph reached clone")
    monkeypatch.setattr(asttools, "clone_ast", forbidden)
    text = "x" * 1200
    tree = ast.Module(body=[ast.Expr(value=ast.Constant(value=text)),
                           ast.Expr(value=ast.Constant(value=text))], type_ignores=[])
    with pytest.raises(astichi.CompiledTemplateFormatError, match="budget|limit"):
        api("compile_ast")(tree)


def test_decoder_graph_alias_cycle_and_duplicate_ids():
    loader = api("load_compiled_template")
    payload = artifact()
    for corruption in ("alias", "cycle", "duplicate"):
        raw = json.loads(payload)
        rows = raw["body"]["syntax"]["nodes"]
        if corruption == "alias":
            body = rows[0]["fields"]["body"]["list"]
            body.append(body[0])
        elif corruption == "cycle":
            rows[0]["fields"]["body"] = {"list": [{"node": 0}]}
        else:
            rows[1]["id"] = 0
        with pytest.raises(astichi.CompiledTemplateFormatError, match="shared|cycle|duplicate"):
            loader(resign(raw))


def test_decoder_byte_node_and_semantic_limits(monkeypatch):
    from astichi.artifacts import codec
    loader = api("load_compiled_template")
    payload = artifact()
    with monkeypatch.context() as guard:
        guard.setattr(codec, "MAX_ARTIFACT_BYTES", len(payload) - 1)
        with pytest.raises(astichi.CompiledTemplateFormatError, match="64 MiB"):
            loader(payload)
    with monkeypatch.context() as guard:
        guard.setattr(codec, "MAX_SYNTAX_NODES", 1)
        with pytest.raises(astichi.CompiledTemplateFormatError, match="node count"):
            loader(payload)
    with monkeypatch.context() as guard:
        guard.setattr(codec, "MAX_SEMANTIC_RECORDS", 1)
        with pytest.raises(astichi.CompiledTemplateFormatError, match="semantic record"):
            loader(payload)


def test_cancellation_is_not_relabelled(monkeypatch):
    payload = artifact()
    loader = api("load_compiled_template")
    import astichi.lower_engine
    def cancelled(**kwargs):
        raise KeyboardInterrupt()
    monkeypatch.setattr(astichi.lower_engine, "register_inventory_template", cancelled)
    with pytest.raises(KeyboardInterrupt):
        loader(payload)


@pytest.mark.parametrize("mutation", [
    lambda body: body.update(producer_version={}),
    lambda body: body["syntax"].update(root=False),
    lambda body: body.update(supported_minors=[[3.0, 12.0], [3.0, 13.0], [3.0, 14.0]]),
])
def test_exact_header_and_root_types(mutation):
    loader = api("load_compiled_template")
    raw = json.loads(artifact())
    mutation(raw["body"])
    with pytest.raises(astichi.CompiledTemplateError):
        loader(resign(raw))


def test_composed_external_specialization_cannot_be_exported():
    piece = astichi.compile("astichi_bind_external(value)\nvalue").bind(value=[7])
    for _ in range(2):
        builder = astichi.build()
        builder.add.Root(piece)
        piece = builder.build()
        with pytest.raises(astichi.CompiledTemplateFormatError, match="specializ"):
            api("export_compiled_template")(piece)


def test_unsupported_minor_rejected():
    if sys.version_info[:2] in ((3, 12), (3, 13), (3, 14)):
        pytest.skip("unsupported-minor rejection is exercised on configured source-only 3.15")
    original = astichi.compile("1")
    tree = ast.parse("1")
    for call, value in ((astichi.export_compiled_template, original),
                        (astichi.load_compiled_template, b"unsupported-runtime"),
                        (astichi.compile_ast, tree)):
        with pytest.raises(astichi.CompiledTemplateCompatibilityError, match="3.12/3.13/3.14"):
            call(value)

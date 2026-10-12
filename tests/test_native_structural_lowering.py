"""Native structural workspace ownership and read-only plan mechanics."""
from __future__ import annotations

import sys

import pytest

import astichi
from astichi.lower_engine.native import load_native_extension
from astichi.lower_engine.facade import ensure_current_native_surface_bundle


@pytest.fixture(autouse=True)
def _astichi_lower_engine_matrix(monkeypatch):
    if sys.version_info[:2] not in ((3, 12), (3, 13), (3, 14)):
        pytest.skip("compiled-template v1 supports CPython 3.12–3.14")
    monkeypatch.setenv("ASTICHI_LOWER_ENGINE", "native-rust")
    monkeypatch.setenv("ASTICHI_LOWER_ENGINE_MATRIX", "1")


def test_structural_workspace_names_are_native_owned_and_epoch_checked(monkeypatch):
    module = load_native_extension(required=True)
    assert module.self_test()
    assert astichi.compile("1").to_executable_ast().body
    monkeypatch.setenv("ASTICHI_LOWER_ENGINE", "python")
    artifact = astichi.export_compiled_template(astichi.compile("first = first + 1", file_name="templates/names.py"))
    monkeypatch.setenv("ASTICHI_LOWER_ENGINE", "native-rust")
    before = module.parser_entry_count()
    piece = astichi.load_compiled_template(artifact)
    engine = module.engine_create()
    try:
        ensure_current_native_surface_bundle(module=module, engine_handle=engine)
        template = piece._lower_template.artifact_binding.register(module, engine)
        prepare = getattr(module, "prepare_structural_workspace", None)
        assert callable(prepare), "missing native-owned structural lowering workspace"
        workspace = prepare(engine, template)
        other = prepare(engine, template)
        tree, addresses = module.structural_workspace_view(engine, workspace)
        from astichi.lowering.native_plan import NativeSyntaxView, NativeLoweringPlan, RenameField
        view = NativeSyntaxView.from_projection(workspace, tree, addresses)
        names = [node for node, _key in addresses if type(node).__name__ == "Name"]
        plan = NativeLoweringPlan(view.workspace_id, view.generation,
            tuple(RenameField(view.key(node), "Name", "id", "first", "second") for node in names))
        fingerprint = view.fingerprint()
        plan.apply(module, engine, workspace)
        assert view.fingerprint() == fingerprint
        with pytest.raises(ValueError, match="generation"):
            plan.apply(module, engine, workspace)
        with pytest.raises(ValueError, match="workspace"):
            plan.apply(module, engine, other)
        changed, _ = module.structural_workspace_view(engine, workspace)
        original, _ = module.structural_workspace_view(engine, other)
        assert changed.body[0].targets[0].id == "second"
        assert original.body[0].targets[0].id == "first"
        assert workspace.generation == 1
        assert module.parser_entry_count() == before
        module.engine_close(engine)
        with pytest.raises(Exception, match="closed"):
            module.structural_workspace_view(engine, workspace)
    finally:
        if not engine.closed:
            module.engine_close(engine)


@pytest.mark.parametrize("shape", ("custom", "nested_cycle", "bool_id", "wrong_kind", "wrong_expected", "identifier", "oversized_actions"))
def test_structural_name_plan_preflight_is_closed_and_atomic(shape, monkeypatch):
    module = load_native_extension(required=True)
    monkeypatch.setenv("ASTICHI_LOWER_ENGINE", "python")
    artifact = astichi.export_compiled_template(astichi.compile("first = 1"))
    monkeypatch.setenv("ASTICHI_LOWER_ENGINE", "native-rust")
    before = module.parser_entry_count()
    piece = astichi.load_compiled_template(artifact)
    engine = module.engine_create()
    try:
        ensure_current_native_surface_bundle(module=module, engine_handle=engine)
        template = piece._lower_template.artifact_binding.register(module, engine)
        workspace = module.prepare_structural_workspace(engine, template)
        tree, addresses = module.structural_workspace_view(engine, workspace)
        node_id = next(key for node, key in addresses if type(node).__name__ == "Name")
        row = (workspace.workspace_id, node_id, "Name", "id", "first", "second")
        class Hook:
            def __str__(self):
                pytest.fail("native plan custom conversion ran")
            def __index__(self):
                pytest.fail("native plan custom index ran")
        if shape == "custom":
            rows = (row[:-1] + (Hook(),),)
        elif shape == "nested_cycle":
            cycle = []
            cycle.append(cycle)
            rows = (row[:-1] + (cycle,),)
        elif shape == "bool_id":
            rows = ((row[0], True, *row[2:]),)
        elif shape == "wrong_kind":
            rows = ((row[0], row[1], "arg", *row[3:]),)
        elif shape == "wrong_expected":
            rows = (row[:4] + ("different", "second"),)
        elif shape == "identifier":
            rows = (row[:-1] + ("not an identifier",),)
        else:
            rows = (row,) * 100_001
        with pytest.raises(ValueError):
            module.apply_structural_names(engine, workspace, workspace.workspace_id, 0, rows)
        after, _ = module.structural_workspace_view(engine, workspace)
        assert after.body[0].targets[0].id == tree.body[0].targets[0].id
        assert workspace.generation == 0
        assert workspace.applied_actions == 0
        assert module.parser_entry_count() == before
    finally:
        module.engine_close(engine)


def test_scope_collision_decisions_are_read_only_and_shared(monkeypatch):
    import ast
    import astichi.hygiene.api as hygiene
    monkeypatch.setenv("ASTICHI_LOWER_ENGINE", "python")
    piece = astichi.compile("value = 1\nclass Box:\n    item = value\n")
    analysis = hygiene.assign_scope_identity(piece)
    original = ast.dump(piece.tree, include_attributes=True)
    planner = getattr(hygiene, "plan_scope_collisions", None)
    assert callable(planner), "missing shared read-only lexical collision planning"
    decisions = planner(analysis)
    assert decisions
    assert ast.dump(piece.tree, include_attributes=True) == original
    hygiene.rename_scope_collisions(analysis)
    occurrences = {occurrence.ordinal: occurrence for occurrence in analysis.occurrences}
    for decision in decisions:
        node = occurrences[decision.ordinal].node
        assert getattr(node, "id", getattr(node, "arg", None)) == decision.emitted_name


@pytest.mark.parametrize("shape", ("bool_generation", "bool_workspace", "custom_generation"))
def test_structural_plan_identity_rejects_conversion_hooks(shape, monkeypatch):
    module = load_native_extension(required=True)
    monkeypatch.setenv("ASTICHI_LOWER_ENGINE", "python")
    payload = astichi.export_compiled_template(astichi.compile("first = 1"))
    monkeypatch.setenv("ASTICHI_LOWER_ENGINE", "native-rust")
    piece = astichi.load_compiled_template(payload)
    engine = module.engine_create()
    try:
        ensure_current_native_surface_bundle(module=module, engine_handle=engine)
        template = piece._lower_template.artifact_binding.register(module, engine)
        workspace = module.prepare_structural_workspace(engine, template)
        class Hook:
            def __index__(self):
                pytest.fail("native identity conversion hook ran")
        owner, generation = workspace.workspace_id, 0
        if shape == "bool_generation":
            generation = False
        elif shape == "bool_workspace":
            owner = bool(owner)
        else:
            generation = Hook()
        with pytest.raises(ValueError, match="exact integer"):
            module.apply_structural_names(engine, workspace, owner, generation, ())
        assert workspace.generation == 0
    finally:
        module.engine_close(engine)


def test_native_statement_splice_validates_old_suite_and_preserves_node_identity(monkeypatch):
    module = load_native_extension(required=True)
    monkeypatch.setenv("ASTICHI_LOWER_ENGINE", "python")
    payload = astichi.export_compiled_template(astichi.compile("if True:\n    first = 1\nsecond = 2\n"))
    monkeypatch.setenv("ASTICHI_LOWER_ENGINE", "native-rust")
    before = module.parser_entry_count()
    piece = astichi.load_compiled_template(payload)
    engine = module.engine_create()
    try:
        ensure_current_native_surface_bundle(module=module, engine_handle=engine)
        template = piece._lower_template.artifact_binding.register(module, engine)
        workspace = module.prepare_structural_workspace(engine, template)
        tree, addresses = module.structural_workspace_view(engine, workspace)
        from astichi.lowering.native_plan import NativeSyntaxView
        view = NativeSyntaxView.from_projection(workspace, tree, addresses)
        apply = getattr(module, "apply_structural_statements", None)
        assert callable(apply), "missing native statement-suite splice application"
        parent = view.key(tree).node_id
        first, second = tree.body
        first_key, second_key = view.key(first).node_id, view.key(second).node_id
        moved = view.key(first.body[0]).node_id
        with pytest.raises(ValueError, match="old suite"):
            apply(engine, workspace, workspace.workspace_id, 0, ((parent, "body", (second_key,), (moved, second_key)),))
        assert workspace.generation == 0
        apply(engine, workspace, workspace.workspace_id, 0, ((parent, "body", (first_key, second_key), (moved, second_key)),))
        result, new_addresses = module.structural_workspace_view(engine, workspace)
        assert result.body[0].targets[0].id == "first"
        assert next(key for node, key in new_addresses if node is result.body[0]) == moved
        assert view.tree.body[0] is first
        assert module.parser_entry_count() == before
    finally:
        module.engine_close(engine)

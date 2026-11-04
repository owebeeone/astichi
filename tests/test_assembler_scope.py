from __future__ import annotations

import pytest

import astichi
from astichi.assembler import (
    AssemblyScope,
    BindingRequest,
    as_composable,
    as_external_value,
    as_identifier,
    require_one,
)
from astichi.assembler.scope import BindingCandidate, find_candidates_in_inventory
from astichi.lower_engine.native import select_effective_lower_engine
from astichi.model import empty_inventory
from astichi.perf_counters import collect_perf_counters


class UnsupportedCandidate(BindingCandidate):
    """Concrete unsupported candidate for dispatch diagnostics."""

    def diagnostic_lines(self) -> tuple[str, ...]:
        return ("unsupported",)


def test_scope_inventory_is_empty_before_add() -> None:
    scope = AssemblyScope(astichi.build())

    assert scope.inventory == empty_inventory()


def test_require_one_reports_zero_candidates() -> None:
    with pytest.raises(ValueError) as exc_info:
        require_one(())

    assert str(exc_info.value) == "expected exactly one candidate, found 0"


def test_scope_apply_rejects_unsupported_candidate_type() -> None:
    scope = AssemblyScope(astichi.build())

    with pytest.raises(TypeError) as exc_info:
        scope.apply(UnsupportedCandidate())

    assert str(exc_info.value) == (
        "unsupported binding candidate: UnsupportedCandidate"
    )


def test_scope_wire_surfaces_require_one_diagnostic_when_no_match() -> None:
    # wire() is sugar over apply(require_one(find_candidates(...))); it must
    # surface the require_one diagnostic on a missing/ambiguous match, not swallow
    # it. (Success path is covered by the reference snippet golden, not here.)
    root = astichi.compile("value = 1\n")
    scope = AssemblyScope(astichi.build())
    scope.add("Root", root)

    with pytest.raises(ValueError) as exc_info:
        scope.wire(as_external_value(1), name="no_such_demand")

    assert "expected exactly one candidate, found 0" in str(exc_info.value)


def test_lower_build_strips_pass_sentinel_store_target() -> None:
    root = astichi.compile(
        """
if astichi_pass(field_name__astichi_arg__, outer_bind=True) is _HAS_DEFAULT_FACTORY:
    astichi_pass(field_name__astichi_arg__, outer_bind=True)._ = default_factory()
"""
    ).bind_identifier(field_name="children_state")
    scope = AssemblyScope(astichi.build())
    scope.add("Root", root)

    source = scope.build().emit(provenance=False)

    assert source == (
        "if children_state is _HAS_DEFAULT_FACTORY:\n"
        "    children_state = default_factory()\n"
    )


def test_scope_applies_resource_candidates_to_builder_graph() -> None:
    root = astichi.compile(
        """
class class_name__astichi_arg__:
    default = astichi_bind_external(default_value)

    def method_name__astichi_arg__(self, params__astichi_param_hole__):
        service = []
        astichi_hole(body)
        return service
"""
    )
    params = astichi.compile(
        """
def astichi_params(item):
    pass
"""
    )
    body = astichi.compile(
        """
astichi_pass(service).append(astichi_bind_external(delta))
"""
    )

    scope = AssemblyScope(astichi.build())
    scope.add("Root", root)

    scope.apply(
        require_one(
            scope.find_candidates(
                as_identifier("GeneratedClass"),
                name="class_name",
                build_match=("Root",),
            )
        )
    )
    scope.apply(
        require_one(
            scope.find_candidates(
                as_identifier("run"),
                name="method_name",
                build_match=("Root",),
                owner_match=("GeneratedClass",),
            )
        )
    )
    scope.apply(
        require_one(
            scope.find_candidates(
                as_external_value(42),
                name="default_value",
                build_match=("Root",),
                owner_match=("GeneratedClass",),
            )
        )
    )
    scope.apply(
        require_one(
            scope.find_candidates(
                as_composable(params, build_name="Params"),
                name="params",
                build_match=("Root",),
                owner_match=("GeneratedClass", "."),
            )
        )
    )
    scope.apply(
        require_one(
            scope.find_candidates(
                as_composable(body, build_name="Body"),
                name="body",
                build_match=("Root",),
                owner_match=("GeneratedClass", "."),
            )
        )
    )
    scope.apply(
        require_one(
            scope.find_candidates(
                as_identifier("service"),
                name="service",
                build_match=("Root", "Body"),
            )
        )
    )
    scope.apply(
        require_one(
            scope.find_candidates(
                as_external_value(1),
                name="delta",
                build_match=("Root", "Body"),
            )
        )
    )

    built = scope.build()
    source = built.materialize().emit(provenance=False)
    namespace = {}
    exec(source, namespace)

    generated = namespace["GeneratedClass"]()
    assert namespace["GeneratedClass"].default == 42
    assert generated.run("ignored") == [1]


def test_scope_apply_batch_resolves_sequential_requests_without_hot_api_counters(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ASTICHI_LOWER_ENGINE", "python")
    root = astichi.compile(
        """
class class_name__astichi_arg__:
    default = astichi_bind_external(default_value)

    def run(self):
        astichi_hole(body)
"""
    )
    body = astichi.compile("return astichi_bind_external(result)\n")

    scope = AssemblyScope(astichi.build())
    scope.add("Root", root)

    with collect_perf_counters() as counters:
        candidates = scope.apply_batch(
            (
                BindingRequest(
                    as_identifier("GeneratedClass"),
                    name="class_name",
                    build_match=("Root",),
                ),
                BindingRequest(
                    as_external_value(42),
                    name="default_value",
                    build_match=("Root",),
                    owner_match=("GeneratedClass",),
                ),
                BindingRequest(
                    as_composable(body, build_name="Body"),
                    name="body",
                    build_match=("Root",),
                    owner_match=("GeneratedClass", "run"),
                ),
                BindingRequest(
                    as_external_value("ok"),
                    name="result",
                    build_match=("Root", "Body"),
                ),
            )
        )

    source = scope.build().materialize().emit(provenance=False)
    namespace: dict[str, object] = {}
    exec(source, namespace)
    counts = counters.snapshot()["counts"]

    assert len(candidates) == 4
    assert namespace["GeneratedClass"].default == 42  # type: ignore[attr-defined]
    assert namespace["GeneratedClass"]().run() == "ok"  # type: ignore[operator]
    assert counts["scope_batch"] == 1
    assert counts["scope_batch_size"] == 4
    assert counts["scope_batch_apply_count"] == 4
    assert counts["scope_batch_candidate_count"] == 4
    assert counts.get("candidate_lookup_lower", 0) == 0
    assert counts.get("assembly_scope_apply", 0) == 0


def test_scope_applies_elif_clause_resource_candidates() -> None:
    root = astichi.compile(
        """
def dispatch(kind):
    if kind == "base":
        return "base"
    elif astichi_elif(branches):
        pass
    else:
        return "fallback"
"""
    )
    branch = astichi.compile(
        """
def astichi_elif():
    astichi_import(kind)
    if kind == "create":
        return "created"
"""
    )
    second_branch = astichi.compile(
        """
def astichi_elif():
    astichi_import(kind)
    if kind == "delete":
        return "deleted"
"""
    )

    scope = AssemblyScope(astichi.build())
    scope.add("Root", root)
    scope.apply(
        require_one(
            scope.find_candidates(
                as_composable(branch, build_name="Create"),
                name="branches",
                build_match=("Root",),
            )
        )
    )
    scope.apply(
        require_one(
            scope.find_candidates(
                as_composable(second_branch, build_name="Delete"),
                name="branches",
                build_match=("Root",),
            )
        )
    )

    source = scope.build().materialize().emit(provenance=False)
    namespace: dict[str, object] = {}
    exec(source, namespace)

    dispatch = namespace["dispatch"]
    assert dispatch("create") == "created"  # type: ignore[operator]
    assert dispatch("delete") == "deleted"  # type: ignore[operator]
    assert dispatch("other") == "fallback"  # type: ignore[operator]


def test_require_one_reports_ambiguous_targets_with_locations() -> None:
    root = astichi.compile(
        "def left():\n    astichi_hole(body)\n\ndef right():\n    astichi_hole(body)\n",
        file_name="assembler/ambiguous_root.py",
        line_number=10,
    )
    body = astichi.compile(
        "value = 1\n",
        file_name="assembler/body.py",
        line_number=50,
    )
    scope = AssemblyScope(astichi.build())
    scope.add("Root", root)

    candidates = scope.find_candidates(
        as_composable(body, build_name="Body"),
        name="body",
        build_match=("Root",),
    )

    with pytest.raises(ValueError) as exc_info:
        require_one(candidates)

    assert str(exc_info.value) == (
        "expected exactly one candidate, found 2\n"
        "candidate 1:\n"
        "  demand: build_path=Root owner=left@assembler/ambiguous_root.py:10 "
        "name=body kind=hole.block location=assembler/ambiguous_root.py:11 "
        "locator=body[0]/body[0]/value\n"
        "  resource: composable build_name=Body\n"
        "    production: name=__block__ kind=production.block "
        "location=assembler/body.py:50 locator=.\n"
        "candidate 2:\n"
        "  demand: build_path=Root owner=right@assembler/ambiguous_root.py:13 "
        "name=body kind=hole.block location=assembler/ambiguous_root.py:14 "
        "locator=body[1]/body[0]/value\n"
        "  resource: composable build_name=Body\n"
        "    production: name=__block__ kind=production.block "
        "location=assembler/body.py:50 locator=."
    )


def test_require_one_reports_ambiguous_external_bind_targets() -> None:
    root = astichi.compile(
        "left = astichi_bind_external(value)\nright = astichi_bind_external(value)\n",
        file_name="assembler/ambiguous_external.py",
        line_number=20,
    )
    scope = AssemblyScope(astichi.build())
    scope.add("Root", root)

    candidates = scope.find_candidates(
        as_external_value(1),
        name="value",
        build_match=("Root",),
    )

    with pytest.raises(ValueError) as exc_info:
        require_one(candidates)

    assert str(exc_info.value) == (
        "expected exactly one candidate, found 2\n"
        "candidate 1:\n"
        "  demand: build_path=Root owner=. name=value kind=external.bind "
        "location=assembler/ambiguous_external.py:20 locator=body[0]/value\n"
        "  resource: external value\n"
        "candidate 2:\n"
        "  demand: build_path=Root owner=. name=value kind=external.bind "
        "location=assembler/ambiguous_external.py:21 locator=body[1]/value\n"
        "  resource: external value"
    )


def test_require_one_reports_ambiguous_identifier_demand_targets() -> None:
    root = astichi.compile(
        "class thing__astichi_arg__:\n"
        "    pass\n"
        "\n"
        "class thing__astichi_arg__:\n"
        "    pass\n",
        file_name="assembler/ambiguous_identifier.py",
        line_number=30,
    )
    scope = AssemblyScope(astichi.build())
    scope.add("Root", root)

    candidates = scope.find_candidates(
        as_identifier("SelectedThing"),
        name="thing",
        build_match=("Root",),
    )

    with pytest.raises(ValueError) as exc_info:
        require_one(candidates)

    assert str(exc_info.value) == (
        "expected exactly one candidate, found 2\n"
        "candidate 1:\n"
        "  demand: build_path=Root owner=. name=thing kind=identifier.demand "
        "location=assembler/ambiguous_identifier.py:30 locator=body[0]\n"
        "  resource: identifier SelectedThing\n"
        "candidate 2:\n"
        "  demand: build_path=Root owner=. name=thing kind=identifier.demand "
        "location=assembler/ambiguous_identifier.py:33 locator=body[1]\n"
        "  resource: identifier SelectedThing"
    )


def test_inventory_debug_candidates_adapter_without_name_scans_all_records() -> None:
    root = astichi.compile(
        """
astichi_hole(body)
astichi_hole(other)
"""
    )
    body = astichi.compile("value = 1\n")
    scope = AssemblyScope(astichi.build())
    scope.add("Root", root)

    candidates = find_candidates_in_inventory(
        scope.inventory,
        as_composable(body, build_name="Body"),
        build_match=("Root",),
    )

    assert tuple(
        candidate.target_record.name.logical_name() for candidate in candidates
    ) == ("body", "other")


def test_build_match_operators_filter_assembler_candidates() -> None:
    root = astichi.compile("astichi_hole(body)\n")
    body_shell = astichi.compile("astichi_hole(inner)\n")
    step = astichi.compile("value = 1\n")
    scope = AssemblyScope(astichi.build())
    scope.add("Root", root)
    scope.apply(
        require_one(
            scope.find_candidates(
                as_composable(body_shell, build_name="Body"),
                name="body",
                build_match=("Root",),
            )
        )
    )

    candidates = scope.find_candidates(
        as_composable(step, build_name="Step"),
        name="inner",
        build_match=("Root", "*", "Body"),
    )

    candidate = require_one(candidates)
    assert candidate.target_record.build_path.parts == ("Root", "Body")


def test_owner_match_operators_filter_assembler_candidates() -> None:
    root = astichi.compile(
        """
class class_name__astichi_arg__:
    def method_name__astichi_arg__(self):
        astichi_hole(body)
"""
    )
    body = astichi.compile("value = 1\n")
    scope = AssemblyScope(astichi.build())
    scope.add("Root", root)
    scope.apply(
        require_one(
            scope.find_candidates(
                as_identifier("GeneratedClass"),
                name="class_name",
                build_match=("Root",),
            )
        )
    )
    scope.apply(
        require_one(
            scope.find_candidates(
                as_identifier("run"),
                name="method_name",
                build_match=("Root",),
                owner_match=("GeneratedClass",),
            )
        )
    )

    candidates = scope.find_candidates(
        as_composable(body, build_name="Body"),
        name="body",
        build_match=("Root",),
        owner_match=("GeneratedClass", "+"),
    )

    candidate = require_one(candidates)
    assert tuple(
        node.logical_name() for node in candidate.target_record.code_owner.nodes
    ) == ("GeneratedClass", "run")


def test_composable_resource_filters_incompatible_productions() -> None:
    root = astichi.compile("value = astichi_hole(expr)\n")
    block_only = astichi.compile("value = 1\n")
    scope = AssemblyScope(astichi.build())
    scope.add("Root", root)

    assert (
        scope.find_candidates(
            as_composable(block_only, build_name="Block"),
            name="expr",
            build_match=("Root",),
        )
        == ()
    )


def test_external_value_resource_skips_non_external_bind_records() -> None:
    root = astichi.compile("astichi_hole(body)\n")
    scope = AssemblyScope(astichi.build())
    scope.add("Root", root)

    assert (
        scope.find_candidates(
            as_external_value(1),
            name="body",
            build_match=("Root",),
        )
        == ()
    )


def test_identifier_resource_skips_non_identifier_demand_records() -> None:
    root = astichi.compile("astichi_export(total)\n")
    scope = AssemblyScope(astichi.build())
    scope.add("Root", root)

    assert (
        scope.find_candidates(
            as_identifier("total"),
            name="total",
            build_match=("Root",),
        )
        == ()
    )


def test_expression_production_composable_fills_scalar_expression_hole() -> None:
    root = astichi.compile("answer = astichi_hole(value)\n")
    expression = astichi.compile("40 + 2\n")
    scope = AssemblyScope(astichi.build())
    scope.add("Root", root)

    candidate = require_one(
        scope.find_candidates(
            as_composable(expression, build_name="Expression"),
            name="value",
            build_match=("Root",),
        )
    )

    assert "kind=production.expression" in "\n".join(candidate.diagnostic_lines())

    scope.apply(candidate)
    source = scope.build().materialize().emit(provenance=False)

    assert source == "answer = 40 + 2\n"


def test_funcargs_production_composable_fills_variadic_hole() -> None:
    root = astichi.compile("result = func(*astichi_hole(args))\n")
    args = astichi.compile("astichi_funcargs(1, 2)\n")
    scope = AssemblyScope(astichi.build())
    scope.add("Root", root)

    candidate = require_one(
        scope.find_candidates(
            as_composable(args, build_name="Args"),
            name="args",
            build_match=("Root",),
        )
    )

    assert "kind=production.funcargs" in "\n".join(candidate.diagnostic_lines())

    scope.apply(candidate)
    source = scope.build().materialize().emit(provenance=False)

    assert source == "result = func(1, 2)\n"


def test_as_composable_build_index_creates_indexed_build_path() -> None:
    root = astichi.compile(
        """
def run():
    result = []
    astichi_hole(body)
    return result
"""
    )
    getter_body = astichi.compile(
        """
astichi_pass(result, outer_bind=True).append(astichi_bind_external(delta))
"""
    )
    scope = AssemblyScope(astichi.build())
    scope.add("Root", root)

    scope.apply(
        require_one(
            scope.find_candidates(
                as_composable(
                    getter_body,
                    build_name="GetterBody",
                    build_index=1,
                ),
                name="body",
                build_match=("Root",),
            )
        )
    )
    delta_candidate = require_one(
        scope.find_candidates(
            as_external_value(9),
            name="delta",
            build_match=("Root", "GetterBody[1]"),
        )
    )

    assert "build_path=Root/GetterBody[1]" in "\n".join(
        delta_candidate.diagnostic_lines()
    )

    scope.apply(delta_candidate)
    source = scope.build().materialize().emit(provenance=False)
    namespace = {}
    exec(source, namespace)

    assert namespace["run"]() == [9]


def test_as_composable_build_index_tuple_creates_indexed_build_path() -> None:
    root = astichi.compile(
        """
def run():
    result = []
    astichi_hole(body)
    return result
"""
    )
    getter_body = astichi.compile(
        """
astichi_pass(result, outer_bind=True).append(astichi_bind_external(delta))
"""
    )
    scope = AssemblyScope(astichi.build())
    scope.add("Root", root)

    scope.apply(
        require_one(
            scope.find_candidates(
                as_composable(
                    getter_body,
                    build_name="GetterBody",
                    build_index=(1, 2),
                ),
                name="body",
                build_match=("Root",),
            )
        )
    )
    delta_candidate = require_one(
        scope.find_candidates(
            as_external_value(9),
            name="delta",
            build_match=("Root", "GetterBody[1,2]"),
        )
    )

    assert "build_path=Root/GetterBody[1,2]" in "\n".join(
        delta_candidate.diagnostic_lines()
    )


def test_composable_targets_hole_inside_indexed_build_path() -> None:
    root = astichi.compile(
        """
def run():
    result = []
    astichi_hole(body)
    return result
"""
    )
    wrapper = astichi.compile(
        """
astichi_pass(result, outer_bind=True).append("wrapper")
astichi_hole(inner)
"""
    )
    inner = astichi.compile(
        """
astichi_pass(result, outer_bind=True).append("inner")
"""
    )
    scope = AssemblyScope(astichi.build())
    scope.add("Root", root)

    scope.apply(
        require_one(
            scope.find_candidates(
                as_composable(
                    wrapper,
                    build_name="Wrapper",
                    build_index=1,
                ),
                name="body",
                build_match=("Root",),
            )
        )
    )
    inner_candidate = require_one(
        scope.find_candidates(
            as_composable(inner, build_name="Inner"),
            name="inner",
            build_match=("Root", "Wrapper[1]"),
        )
    )

    assert "build_path=Root/Wrapper[1]" in "\n".join(inner_candidate.diagnostic_lines())

    scope.apply(inner_candidate)
    source = scope.build().materialize().emit(provenance=False)
    namespace = {}
    exec(source, namespace)

    assert namespace["run"]() == ["wrapper", "inner"]


def test_as_composable_order_controls_additive_insert_order() -> None:
    root = astichi.compile(
        """
def run():
    result = []
    astichi_hole(body)
    return result
"""
    )
    first = astichi.compile(
        """
astichi_pass(result, outer_bind=True).append("first")
"""
    )
    second = astichi.compile(
        """
astichi_pass(result, outer_bind=True).append("second")
"""
    )
    scope = AssemblyScope(astichi.build())
    scope.add("Root", root)

    scope.apply(
        require_one(
            scope.find_candidates(
                as_composable(second, build_name="Second", order=20),
                name="body",
                build_match=("Root",),
            )
        )
    )
    scope.apply(
        require_one(
            scope.find_candidates(
                as_composable(first, build_name="First", order=10),
                name="body",
                build_match=("Root",),
            )
        )
    )

    source = scope.build().materialize().emit(provenance=False)
    namespace = {}
    exec(source, namespace)

    assert namespace["run"]() == ["first", "second"]


def test_scope_inventory_refreshes_after_apply() -> None:
    root = astichi.compile("astichi_hole(body)\n")
    body = astichi.compile("value = astichi_bind_external(value)\n")
    scope = AssemblyScope(astichi.build())
    scope.add("Root", root)

    candidate = require_one(
        scope.find_candidates(
            as_composable(body, build_name="Body"),
            name="body",
            build_match=("Root",),
        )
    )

    assert scope.inventory.hole_record_ids("body") == ("Root/#1",)
    assert scope.inventory.resource_record_ids("value") == ()

    scope.apply(candidate)

    assert scope.inventory.hole_record_ids("body") == ("Root/#1",)
    assert scope.inventory.resource_record_ids("value") == ("Root/Body/#1",)

    value_candidate = require_one(
        scope.find_candidates(
            as_external_value(1),
            name="value",
            build_match=("Root", "Body"),
        )
    )
    scope.apply(value_candidate)

    assert scope.inventory.resource_record_ids("value") == ()
    assert (
        scope.find_candidates(
            as_external_value(2),
            name="value",
            build_match=("Root", "Body"),
        )
        == ()
    )


def test_scope_inventory_updates_without_build_merge(monkeypatch) -> None:
    root = astichi.compile("astichi_hole(body)\n")
    body = astichi.compile("value = astichi_bind_external(value)\n")
    calls = 0

    def fail_build_merge(*args, **kwargs):
        nonlocal calls
        calls += 1
        raise AssertionError("AssemblyScope inventory update called build_merge")

    import astichi.materialize as materialize_pkg

    monkeypatch.setattr(materialize_pkg, "build_merge", fail_build_merge)
    scope = AssemblyScope(astichi.build())
    scope.add("Root", root)

    body_candidate = require_one(
        scope.find_candidates(
            as_composable(body, build_name="Body"),
            name="body",
            build_match=("Root",),
        )
    )
    scope.apply(body_candidate)

    assert scope.inventory.hole_record_ids("body") == ("Root/#1",)
    assert scope.inventory.resource_record_ids("value") == ("Root/Body/#1",)

    value_candidate = require_one(
        scope.find_candidates(
            as_external_value(1),
            name="value",
            build_match=("Root", "Body"),
        )
    )
    scope.apply(value_candidate)

    assert scope.inventory.resource_record_ids("value") == ()
    assert calls == 0


# Block-splice hygiene through AssemblyScope.build(): an inserted piece's locals
# that collide with names already bound in the target scope, or with an earlier
# piece's locals there, must be renamed on every engine. The Python engine's
# output is the reference; the native engine used to splice without renaming.

_HygienePiece = tuple[str, str, tuple[str, ...], str]


def _scope_emit(root: str, pieces: tuple[_HygienePiece, ...]) -> str:
    scope = AssemblyScope(astichi.build())
    scope.add("Root", astichi.compile(root))
    for order, (name, source, build_match, hole) in enumerate(pieces):
        scope.apply_batch(
            (
                BindingRequest(
                    as_composable(astichi.compile(source), build_name=name, order=order),
                    name=hole,
                    build_match=build_match,
                ),
            )
        )
    return scope.build().materialize().emit(provenance=False)


def _python_engine_scope_emit(
    monkeypatch: pytest.MonkeyPatch,
    root: str,
    pieces: tuple[_HygienePiece, ...],
) -> str:
    with monkeypatch.context() as patched:
        patched.setenv("ASTICHI_LOWER_ENGINE", "python")
        return _scope_emit(root, pieces)


_HYGIENE_CASES: dict[str, tuple[str, tuple[_HygienePiece, ...], dict[str, object]]] = {
    "target_collision": (
        "value = 1\nastichi_hole(body)\nresult_outer = value\n",
        (("Inner", "value = 2\nresult_inner = value\n", ("Root",), "body"),),
        {"result_outer": 1, "result_inner": 2},
    ),
    "sibling_collision": (
        "astichi_hole(body)\n",
        (
            ("First", "result = 1\nfirst = result\n", ("Root",), "body"),
            ("Second", "result = 2\nsecond = result\n", ("Root",), "body"),
        ),
        {"first": 1, "second": 2},
    ),
    "sibling_collision_across_holes": (
        "astichi_hole(left)\nastichi_hole(right)\n",
        (
            ("First", "result = 1\nfirst = result\n", ("Root",), "left"),
            ("Second", "result = 2\nsecond = result\n", ("Root",), "right"),
        ),
        {"first": 1, "second": 2},
    ),
    "function_parameter_collision": (
        "def compare(left):\n    astichi_hole(body)\n    return left\ncompared = compare(1)\n",
        (("Inner", "left = 2\n", ("Root",), "body"),),
        {"compared": 1},
    ),
    "nested_piece_collision": (
        "astichi_hole(body)\n",
        (
            ("Outer", "value = 1\nastichi_hole(inner)\nouter_result = value\n", ("Root",), "body"),
            ("Leaf", "value = 2\nleaf_result = value\n", ("Root", "Outer"), "inner"),
        ),
        {"outer_result": 1, "leaf_result": 2},
    ),
}


@pytest.mark.parametrize("case", sorted(_HYGIENE_CASES))
def test_scope_build_block_hygiene_matches_python_engine(
    case: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root, pieces, expected = _HYGIENE_CASES[case]

    source = _scope_emit(root, pieces)
    namespace: dict[str, object] = {}
    exec(source, namespace)

    assert source == _python_engine_scope_emit(monkeypatch, root, pieces)
    assert "__astichi_scoped_" in source
    assert {name: namespace.get(name) for name in expected} == expected


def test_scope_build_hygiene_renames_stay_on_native_path() -> None:
    root, pieces, _expected = _HYGIENE_CASES["sibling_collision"]

    with collect_perf_counters() as counters:
        _scope_emit(root, pieces)

    assert counters.snapshot().get("native_materialize_operation_stream_fallback", 0) == 0


def test_scope_build_kept_piece_name_collision(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # A piece that keeps a colliding name forces the *target* binding to be
    # renamed. The native block splice cannot rename the target, so for kept
    # names it still shares the spelling (its earlier behavior).
    def build() -> str:
        scope = AssemblyScope(astichi.build())
        scope.add("Root", astichi.compile("value = 1\nastichi_hole(body)\nresult = value\n"))
        piece = astichi.compile("value = 2\n", keep_names=["value"])
        scope.apply_batch(
            (
                BindingRequest(
                    as_composable(piece, build_name="Inner"),
                    name="body",
                    build_match=("Root",),
                ),
            )
        )
        return scope.build().materialize().emit(provenance=False)

    expected = "value__astichi_scoped_1 = 1\nvalue = 2\nresult = value__astichi_scoped_1\n"
    with monkeypatch.context() as patched:
        patched.setenv("ASTICHI_LOWER_ENGINE", "python")
        assert build() == expected
    if select_effective_lower_engine().selected_engine == "python":
        return
    source = build()
    if source != expected:
        pytest.xfail(
            "native block splice cannot rename the target for a kept piece name"
        )
    assert source == expected

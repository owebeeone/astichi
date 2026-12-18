from __future__ import annotations

import ast
import textwrap

import pytest

import astichi


def _piece(source: str):
    return astichi.compile(textwrap.dedent(source).strip() + "\n")


def _exec_emitted(composable) -> dict[str, object]:
    source = composable.emit(provenance=False)
    namespace: dict[str, object] = {}
    exec(compile(source, "<test>", "exec"), namespace)  # noqa: S102
    return namespace


def _collect_insert_refs(composable) -> list[str]:
    refs: list[str] = []
    for node in ast.walk(composable.tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for decorator in node.decorator_list:
            if not isinstance(decorator, ast.Call):
                continue
            if not isinstance(decorator.func, ast.Name):
                continue
            if decorator.func.id != "astichi_insert":
                continue
            for keyword in decorator.keywords:
                if keyword.arg == "ref":
                    refs.append(ast.unparse(keyword.value))
    return sorted(refs)


def _prefixed_values(
    namespace: dict[str, object],
    prefix: str,
) -> list[object]:
    return [value for key, value in namespace.items() if key.startswith(prefix)]


def _trace_root_piece():
    return _piece(
        """
        trace = []
        astichi_hole(body)
        result = trace
        """
    )


def _trace_leaf_piece(label: str):
    return _piece(
        f"""
        astichi_pass(trace).append({label!r})
        """
    )


def _events_root_piece():
    return _piece(
        """
        events = []
        astichi_hole(body)
        result = events
        """,
    )


def _loop_piece(domain_source: str, *, bind_external: bool):
    bind_prefix = "astichi_bind_external(DOMAIN)\n" if bind_external else ""
    return _piece(
        f"""
        {bind_prefix}for x in astichi_for({domain_source}):
            astichi_hole(step)
        """
    )


def _inventory_text(*lines: str) -> str:
    return "\n".join(lines)


_NESTED_UNROLL_STAGE1_INVENTORY = _inventory_text(
    "records:",
    "  #1 build_path=. code_owner=. name=__block__ "
    "kind=production.block locator=.",
    "  Root/#1 build_path=Root code_owner=. name=PREFIX "
    "kind=external.bind locator=body[0]/value",
    "  Root/#2 build_path=Root code_owner=. name=outer "
    "kind=hole.block locator=body[3]/body[0]/value",
    "  Root/#3 build_path=Root code_owner=. name=inner "
    "kind=hole.block locator=body[3]/body[1]/body[0]/value",
    "",
    "resource_map:",
    "  PREFIX: Root/#1",
    "  __block__: #1",
    "  inner: Root/#3",
    "  outer: Root/#2",
    "",
    "port_map:",
    "  PREFIX: Root/#1",
    "  __block__: #1",
    "  inner: Root/#3",
    "  outer: Root/#2",
    "",
    "hole_map:",
    "  inner: Root/#3",
    "  outer: Root/#2",
    "",
    "production_map:",
    "  __block__: #1",
)

_NESTED_UNROLL_STAGE2_INVENTORY = _inventory_text(
    "records:",
    "  #1 build_path=. code_owner=. name=__block__ "
    "kind=production.block locator=.",
    "  Pipeline/#3 build_path=Pipeline code_owner=__astichi_root__Root__ "
    "name=outer kind=hole.block locator=body[1]/body[2]/body[0]/value",
    "  Pipeline/#4 build_path=Pipeline code_owner=__astichi_root__Root__ "
    "name=inner kind=hole.block "
    "locator=body[1]/body[2]/body[1]/body[0]/value",
    "",
    "resource_map:",
    "  __block__: #1",
    "  inner: Pipeline/#4",
    "  outer: Pipeline/#3",
    "",
    "port_map:",
    "  __block__: #1",
    "  inner: Pipeline/#4",
    "  outer: Pipeline/#3",
    "",
    "hole_map:",
    "  inner: Pipeline/#4",
    "  outer: Pipeline/#3",
    "",
    "production_map:",
    "  __block__: #1",
)

_NESTED_UNROLL_STAGE3_EVENTS = (
    "Pipeline/Inner00/#1, Pipeline/Inner01/#1, Pipeline/Inner10/#1, "
    "Pipeline/Inner11/#1, Pipeline/Outer0/#1, Pipeline/Outer1/#1"
)

_NESTED_UNROLL_STAGE3_INVENTORY = _inventory_text(
    "records:",
    "  #1 build_path=. code_owner=. name=__block__ "
    "kind=production.block locator=.",
    "  Pipeline/#3 build_path=Pipeline "
    "code_owner=__astichi_root__Pipeline__ name=outer__iter_0 "
    "kind=hole.block locator=body[1]/body[2]/value",
    "  Pipeline/#4 build_path=Pipeline "
    "code_owner=__astichi_root__Pipeline__ name=inner__iter_0_0 "
    "kind=hole.block locator=body[1]/body[3]/value",
    "  Pipeline/#5 build_path=Pipeline "
    "code_owner=__astichi_root__Pipeline__ name=inner__iter_0_1 "
    "kind=hole.block locator=body[1]/body[4]/value",
    "  Pipeline/#6 build_path=Pipeline "
    "code_owner=__astichi_root__Pipeline__ name=outer__iter_1 "
    "kind=hole.block locator=body[1]/body[5]/value",
    "  Pipeline/#7 build_path=Pipeline "
    "code_owner=__astichi_root__Pipeline__ name=inner__iter_1_0 "
    "kind=hole.block locator=body[1]/body[6]/value",
    "  Pipeline/#8 build_path=Pipeline "
    "code_owner=__astichi_root__Pipeline__ name=inner__iter_1_1 "
    "kind=hole.block locator=body[1]/body[7]/value",
    "  Pipeline/Inner00/#1 build_path=Pipeline/Inner00 code_owner=. "
    "name=events kind=identifier.demand locator=body[0]/value/func/value",
    "  Pipeline/Inner01/#1 build_path=Pipeline/Inner01 code_owner=. "
    "name=events kind=identifier.demand locator=body[0]/value/func/value",
    "  Pipeline/Inner10/#1 build_path=Pipeline/Inner10 code_owner=. "
    "name=events kind=identifier.demand locator=body[0]/value/func/value",
    "  Pipeline/Inner11/#1 build_path=Pipeline/Inner11 code_owner=. "
    "name=events kind=identifier.demand locator=body[0]/value/func/value",
    "  Pipeline/Outer0/#1 build_path=Pipeline/Outer0 code_owner=. "
    "name=events kind=identifier.demand locator=body[0]/value/func/value",
    "  Pipeline/Outer1/#1 build_path=Pipeline/Outer1 code_owner=. "
    "name=events kind=identifier.demand locator=body[0]/value/func/value",
    "",
    "resource_map:",
    "  __block__: #1",
    f"  events: {_NESTED_UNROLL_STAGE3_EVENTS}",
    "  inner__iter_0_0: Pipeline/#4",
    "  inner__iter_0_1: Pipeline/#5",
    "  inner__iter_1_0: Pipeline/#7",
    "  inner__iter_1_1: Pipeline/#8",
    "  outer__iter_0: Pipeline/#3",
    "  outer__iter_1: Pipeline/#6",
    "",
    "port_map:",
    "  __block__: #1",
    f"  events: {_NESTED_UNROLL_STAGE3_EVENTS}",
    "  inner__iter_0_0: Pipeline/#4",
    "  inner__iter_0_1: Pipeline/#5",
    "  inner__iter_1_0: Pipeline/#7",
    "  inner__iter_1_1: Pipeline/#8",
    "  outer__iter_0: Pipeline/#3",
    "  outer__iter_1: Pipeline/#6",
    "",
    "hole_map:",
    "  inner__iter_0_0: Pipeline/#4",
    "  inner__iter_0_1: Pipeline/#5",
    "  inner__iter_1_0: Pipeline/#7",
    "  inner__iter_1_1: Pipeline/#8",
    "  outer__iter_0: Pipeline/#3",
    "  outer__iter_1: Pipeline/#6",
    "",
    "identifier_map:",
    f"  events: {_NESTED_UNROLL_STAGE3_EVENTS}",
    "",
    "production_map:",
    "  __block__: #1",
)


def _nested_unroll_stage1():
    stage1 = astichi.build()
    stage1.add.Root(
        _piece(
            """
            astichi_bind_external(PREFIX)
            events = []
            events.append(PREFIX)
            for outer_index in astichi_for((0, 1)):
                astichi_hole(outer)
                for inner_index in astichi_for((0, 1)):
                    astichi_hole(inner)
            result = events
            """
        )
    )
    return stage1.build()


def _nested_unroll_stage2(stage1_result, label: str):
    stage2 = astichi.build()
    stage2.add.Pipeline(stage1_result.bind(PREFIX=label))
    return stage2.build()


def _add_nested_inner_edges(stage3) -> None:
    stage3.add.Inner00(
        _piece('astichi_pass(events, outer_bind=True).append("inner00")')
    )
    stage3.Pipeline.inner[0][0].add.Inner00(order=0)

    stage3.add.Inner01(
        _piece('astichi_pass(events, outer_bind=True).append("inner01")')
    )
    stage3.Pipeline.inner[0][1].add.Inner01(order=0)

    stage3.add.Inner10(
        _piece('astichi_pass(events, outer_bind=True).append("inner10")')
    )
    stage3.Pipeline.inner[1][0].add.Inner10(order=0)

    stage3.add.Inner11(
        _piece('astichi_pass(events, outer_bind=True).append("inner11")')
    )
    stage3.Pipeline.inner[1][1].add.Inner11(order=0)


def _add_nested_outer_edges(stage3) -> None:
    stage3.add.Outer0(
        _piece('astichi_pass(events, outer_bind=True).append("outer0")')
    )
    stage3.Pipeline.outer[0].add.Outer0(order=0)

    stage3.add.Outer1(
        _piece('astichi_pass(events, outer_bind=True).append("outer1")')
    )
    stage3.Pipeline.outer[1].add.Outer1(order=0)


def _build_nested_inner_first_case(label: str):
    built_stage1 = _nested_unroll_stage1()
    built_stage2 = _nested_unroll_stage2(built_stage1, label)
    stage3 = astichi.build()
    stage3.add.Pipeline(built_stage2)
    _add_nested_inner_edges(stage3)
    _add_nested_outer_edges(stage3)
    return built_stage1, built_stage2, stage3.build(unroll="auto")


def _build_nested_outer_first_case(label: str):
    built_stage1 = _nested_unroll_stage1()
    built_stage2 = _nested_unroll_stage2(built_stage1, label)
    stage3 = astichi.build()
    stage3.add.Pipeline(built_stage2)
    _add_nested_outer_edges(stage3)
    _add_nested_inner_edges(stage3)
    return built_stage1, built_stage2, stage3.build(unroll="auto")


def _assert_nested_unroll_result(merged, label: str) -> None:
    refs = _collect_insert_refs(merged)
    assert "Pipeline" in refs
    assert "Pipeline.Outer0[0]" in refs
    assert "Pipeline.Outer1[1]" in refs
    assert "Pipeline.Inner00[0, 0]" in refs
    assert "Pipeline.Inner01[0, 1]" in refs
    assert "Pipeline.Inner10[1, 0]" in refs
    assert "Pipeline.Inner11[1, 1]" in refs

    materialized = merged.materialize()
    source = materialized.emit(provenance=False)
    assert "astichi_for" not in source
    assert "astichi_hole" not in source

    namespace = _exec_emitted(materialized)
    assert namespace["result"] == [
        label,
        "outer0",
        "inner00",
        "inner01",
        "outer1",
        "inner10",
        "inner11",
    ]


def _ordered_trace(stage_depth: int, first_order: int, second_order: int) -> list[str]:
    assert stage_depth in (1, 2, 3)

    if stage_depth == 1:
        builder = astichi.build()
        builder.add.Root(_trace_root_piece())
        builder.add.First(_trace_leaf_piece("first"))
        builder.add.Second(_trace_leaf_piece("second"))
        builder.Root.body.add.First(order=first_order)
        builder.Root.body.add.Second(order=second_order)
        builder.assign.First.trace.to().Root.trace
        builder.assign.Second.trace.to().Root.trace
        materialized = builder.build().materialize()
        return _exec_emitted(materialized)["result"]

    stage1 = astichi.build()
    stage1.add.Root(_piece("astichi_hole(body)\n"))
    stage1.add.First(_trace_leaf_piece("first"))
    stage1.add.Second(_trace_leaf_piece("second"))
    stage1.Root.body.add.First(order=first_order)
    stage1.Root.body.add.Second(order=second_order)
    built = stage1.build()

    if stage_depth == 2:
        stage2 = astichi.build()
        stage2.add.Root(_trace_root_piece())
        stage2.add.Nested(built)
        stage2.Root.body.add.Nested(order=0)
        stage2.assign.Nested.Root.trace.to().Root.trace
        materialized = stage2.build().materialize()
        return _exec_emitted(materialized)["result"]

    stage2 = astichi.build()
    stage2.add.Middle(_piece("astichi_hole(body)\n"))
    stage2.add.Nested(built)
    stage2.Middle.body.add.Nested(order=0)
    mid_built = stage2.build()

    stage3 = astichi.build()
    stage3.add.Root(_trace_root_piece())
    stage3.add.Pipeline(mid_built)
    stage3.Root.body.add.Pipeline(order=0)
    stage3.assign.Pipeline.Middle.trace.to().Root.trace
    materialized = stage3.build().materialize()
    return _exec_emitted(materialized)["result"]


def test_v3_spine_multistage_deep_order_trace() -> None:
    stage1 = astichi.build()
    stage1.add.Root(_piece("astichi_hole(body)\n"))
    stage1.add.First(_trace_leaf_piece("first"))
    stage1.add.Second(_trace_leaf_piece("second"))
    stage1.Root.body.add.First(order=0)
    stage1.Root.body.add.Second(order=0)
    built = stage1.build()

    demand_names = {port.name for port in built.demand_ports}
    assert "trace" in demand_names

    stage2 = astichi.build()
    stage2.add.Root(_trace_root_piece())
    stage2.add.After(_trace_leaf_piece("after"))
    stage2.add.Before(_trace_leaf_piece("before"))
    stage2.add.Nested(built)
    stage2.Root.body.add.After(order=0)
    stage2.Root.body.add.Nested(order=1)
    stage2.Root.body.add.Before(order=2)
    stage2.assign.After.trace.to().Root.trace
    stage2.assign.Before.trace.to().Root.trace
    stage2.assign.Nested.Root.trace.to().Root.trace

    materialized = stage2.build().materialize()
    source = materialized.emit(provenance=False)
    assert "astichi_hole" not in source
    assert "astichi_insert" not in source

    namespace = _exec_emitted(materialized)
    assert namespace["result"] == ["after", "first", "second", "before"]


@pytest.mark.parametrize(
    (
        "domain_source",
        "bind_external",
        "bind_value",
        "unroll_mode",
        "expected_labels",
    ),
    [
        ("DOMAIN", True, (10, 20), "auto", ["first", "second"]),
        ("DOMAIN", True, [7, 9], True, ["first", "second"]),
        ("(1, 2, 3)", False, None, "auto", ["first", "second", "third"]),
    ],
)
def test_v3_late_bind_and_delayed_unroll_matrix(
    domain_source: str,
    bind_external: bool,
    bind_value: object | None,
    unroll_mode: bool | str,
    expected_labels: list[str],
) -> None:
    root_piece = _events_root_piece()
    loop_piece = _loop_piece(domain_source, bind_external=bind_external)

    stage1 = astichi.build()
    stage1.add.Root(root_piece)
    stage1.add.Loop(loop_piece)
    stage1.Root.body.add.Loop(order=0)
    built = stage1.build()

    pipeline_piece = built if bind_value is None else built.bind(DOMAIN=bind_value)

    stage2 = astichi.build()
    stage2.add.Pipeline(pipeline_piece)
    for index, label in enumerate(expected_labels):
        step_name = f"Step{index}"
        getattr(stage2.add, step_name)(_piece(
            f"""
            astichi_pass(events, outer_bind=True).append({label!r})
            """
        ))
        getattr(stage2.Pipeline.Root.Loop.step[index].add, step_name)(order=index)

    merged = stage2.build(unroll=unroll_mode)
    refs = _collect_insert_refs(merged)
    assert "Pipeline.Root.Loop" in refs
    for index in range(len(expected_labels)):
        assert f"Pipeline.Root.Loop.Step{index}[{index}]" in refs

    materialized = merged.materialize()
    source = materialized.emit(provenance=False)
    assert "astichi_for" not in source

    namespace = _exec_emitted(materialized)
    assert namespace["result"] == expected_labels


def test_v3_import_chain_threads_through_intermediate_unrolled_scope() -> None:
    stage1 = astichi.build()
    stage1.add.Root(_events_root_piece())
    stage1.add.Loop(
        _piece(
            """
            astichi_import(events, outer_bind=True)
            for x in astichi_for((1, 2, 3)):
                astichi_hole(step)
            """
        )
    )
    stage1.Root.body.add.Loop(order=0)
    built = stage1.build()

    stage2 = astichi.build()
    stage2.add.Pipeline(built)
    for index, label in enumerate(["first", "second", "third"]):
        step_name = f"Step{index}"
        getattr(stage2.add, step_name)(
            _piece(
                f"""
                astichi_import(events, outer_bind=True)
                events.append({label!r})
                """
            )
        )
        getattr(stage2.Pipeline.Root.Loop.step[index].add, step_name)(order=index)

    materialized = stage2.build(unroll="auto").materialize()
    source = materialized.emit(provenance=False)
    assert "events__astichi_scoped_" not in source

    namespace = _exec_emitted(materialized)
    assert namespace["result"] == ["first", "second", "third"]


def test_v3_nested_unroll_after_independent_stage_resolution() -> None:
    inner_stage1, inner_stage2, inner_merged = _build_nested_inner_first_case(
        "inner-first"
    )
    assert str(inner_stage1.inventory) == _NESTED_UNROLL_STAGE1_INVENTORY
    assert str(inner_stage2.inventory) == _NESTED_UNROLL_STAGE2_INVENTORY
    assert "astichi_for" in ast.unparse(inner_stage2.tree)
    assert str(inner_merged.inventory) == _NESTED_UNROLL_STAGE3_INVENTORY
    _assert_nested_unroll_result(inner_merged, "inner-first")

    outer_stage1, outer_stage2, outer_merged = _build_nested_outer_first_case(
        "outer-first"
    )
    assert str(outer_stage1.inventory) == _NESTED_UNROLL_STAGE1_INVENTORY
    assert str(outer_stage2.inventory) == _NESTED_UNROLL_STAGE2_INVENTORY
    assert "astichi_for" in ast.unparse(outer_stage2.tree)
    assert str(outer_merged.inventory) == _NESTED_UNROLL_STAGE3_INVENTORY
    _assert_nested_unroll_result(outer_merged, "outer-first")


def test_v3_spine_stage_built_import_demand_bound_later() -> None:
    stage1 = astichi.build()
    stage1.add.Step(
        _piece(
            """
            astichi_import(counter)
            counter = counter + 2
            """
        )
    )
    built = stage1.build()

    demand_names = {port.name for port in built.demand_ports}
    assert "counter" in demand_names

    stage2 = astichi.build()
    stage2.add.Root(
        _piece(
            """
            astichi_keep(counter)
            counter = 10
            astichi_hole(body)
            result = counter
            """
        )
    )
    stage2.add.StageBuilt(built)
    stage2.Root.body.add.StageBuilt(order=0)
    stage2.assign.StageBuilt.Step.counter.to().Root.counter

    namespace = _exec_emitted(stage2.build().materialize())
    assert namespace["counter"] == 12
    assert namespace["result"] == 12


def test_nested_saved_shells_receive_only_their_addressed_contribution() -> None:
    first = astichi.build()
    first.add.Host(_piece("""
        def fn(flag):
            if flag:
                astichi_hole(left)
            else:
                astichi_hole(right)
    """))
    first.add.Left(_piece("astichi_hole(slot)"))
    first.add.Right(_piece("astichi_hole(slot)"))
    first.Host.left.add.Left()
    first.Host.right.add.Right()

    second = astichi.build()
    second.add.Saved(first.build())
    second.add.Yes(_piece("return 42"))
    second.add.No(_piece("return 17"))
    second.Saved.Host.Left.slot.add.Yes()
    second.Saved.Host.Right.slot.add.No()
    for _ in range(2):
        tree = second.to_executable_ast()
        assert sum(isinstance(node, ast.Return) for node in ast.walk(tree)) == 2
        ns = {}
        exec(compile(tree, "<nested>", "exec"), ns)
        assert (ns["fn"](True), ns["fn"](False)) == (42, 17)


@pytest.mark.parametrize("provenance", [False, True])
@pytest.mark.parametrize("fluent", [False, True])
def test_reload_before_nested_placement_preserves_address_and_cache_key(
    monkeypatch: pytest.MonkeyPatch, tmp_path, provenance: bool, fluent: bool
) -> None:
    # Exercise the native production placeholder as well as the Python path.
    monkeypatch.delenv("ASTICHI_LOWER_ENGINE_MATRIX", raising=False)
    cache = astichi.GeneratedAstCache(tmp_path)
    for flag, expected in ((1, 42), (2, 17), (1, 42)):
        first = astichi.build()
        first.add.Host(_piece(f"def fn():\n if {flag} == 1:\n  astichi_hole(a)\n return 17"))
        first.add.Child(_piece("astichi_hole(b)"))
        first.Host.a.add.Child()
        text = first.build().emit(provenance=provenance)
        second = astichi.build()
        second.add.Saved(astichi.compile(text, source_kind="astichi-emitted"))
        second.add.Leaf(_piece("return 42"))
        if fluent:
            second.Saved.Host.Child.b.add.Leaf()
        else:
            second.target(
                root_instance="Saved", ref_path=("Host", "Child"), target_name="b"
            ).add("Leaf")
        tree = second.to_executable_ast(cache=cache)
        assert sum(isinstance(n, ast.Constant) and n.value == 42 for n in ast.walk(tree)) == 1
        ns = {}
        exec(compile(tree, "<reloaded>", "exec"), ns)
        assert ns["fn"]() == expected


def test_v3_spine_descendant_ref_paths_survive_stage_boundary() -> None:
    stage1 = astichi.build()
    stage1.add.Root(_piece("astichi_hole(body)\n"))
    stage1.add.Parse(_piece("astichi_hole(body)\n"))
    stage1.add.Normalize(_piece("value = 1\n"))
    stage1.Root.body.add.Parse(order=0)
    stage1.Parse.body.add.Normalize(order=0)
    built = stage1.build()

    stage2 = astichi.build()
    stage2.add.Outer(_piece("astichi_hole(body)\n"))
    stage2.add.Pipeline(built)
    stage2.Outer.body.add.Pipeline(order=0)
    merged = stage2.build()

    assert _collect_insert_refs(merged) == [
        "Outer",
        "Outer.Pipeline",
        "Outer.Pipeline.Root",
        "Outer.Pipeline.Root.Parse",
        "Outer.Pipeline.Root.Parse.Normalize",
    ]


def test_v3_spine_descendant_add_and_assign_match_same_shell_path() -> None:
    stage1 = astichi.build()
    stage1.add.Root(_piece("astichi_hole(body)\n"))
    stage1.add.Right(
        _piece(
            """
            astichi_keep(total)
            total = 20
            """
        )
    )
    stage1.add.Left(
        _piece(
            """
            astichi_keep(total)
            total = 10
            """
        )
    )
    stage1.add.Parse(_piece("astichi_hole(body)\n"))
    stage1.Root.body.add.Right(order=0)
    stage1.Root.body.add.Left(order=1)
    stage1.Root.body.add.Parse(order=2)
    built = stage1.build()

    stage2 = astichi.build()
    stage2.add.Pipeline(built)
    stage2.add.Step(
        _piece(
            """
            astichi_import(total)
            step_result = total + 1
            astichi_export(step_result)
            """
        )
    )
    stage2.Pipeline.Root.Parse.body.add.Step(order=0)
    stage2.assign.Step.total.to().Pipeline.Root.Right.total

    merged = stage2.build()
    refs = _collect_insert_refs(merged)
    assert "Pipeline.Root.Parse.Step" in refs
    assert all(not ref.startswith("Pipeline.Root.Left.Step") for ref in refs)
    assert all(not ref.startswith("Pipeline.Root.Right.Step") for ref in refs)

    namespace = _exec_emitted(merged.materialize())
    assert _prefixed_values(namespace, "step_result") == [21]


def test_v3_spine_reuse_same_built_composable_with_distinct_bindings() -> None:
    stage1 = astichi.build()
    stage1.add.Unit(
        _piece(
            """
            astichi_import(counter)
            result = counter + 1
            astichi_export(result)
            """
        )
    )
    built = stage1.build()

    stage2 = astichi.build()
    stage2.add.AInit(
        _piece(
            """
            astichi_keep(left_counter)
            left_counter = 10
            """
        )
    )
    stage2.add.BInit(
        _piece(
            """
            astichi_keep(right_counter)
            right_counter = 20
            """
        )
    )
    stage2.add.First(built)
    stage2.add.Second(built)
    stage2.assign.First.counter.to().AInit.left_counter
    stage2.assign.Second.counter.to().BInit.right_counter

    namespace = _exec_emitted(stage2.build().materialize())
    assert sorted(_prefixed_values(namespace, "result")) == [11, 21]


def test_v3_spine_export_survives_stage_boundary() -> None:
    stage1 = astichi.build()
    stage1.add.Exporter(
        _piece(
            """
            value = 42
            astichi_export(value)
            """
        )
    )
    built = stage1.build()

    assert "value" in {port.name for port in built.supply_ports}

    stage2 = astichi.build()
    stage2.add.Pipeline(built)
    reused = stage2.build()

    assert "value" in {port.name for port in reused.supply_ports}

    source = reused.materialize().emit(provenance=False)
    assert "astichi_export" not in source
    assert "value = 42" in source


@pytest.mark.parametrize(
    ("stage_depth", "first_order", "second_order", "expected"),
    [
        (1, 0, 1, ["first", "second"]),
        (2, 1, 0, ["second", "first"]),
        (3, 0, 0, ["first", "second"]),
    ],
)
def test_v3_ordering_matrix(
    stage_depth: int,
    first_order: int,
    second_order: int,
    expected: list[str],
) -> None:
    assert _ordered_trace(stage_depth, first_order, second_order) == expected


def test_v3_identifier_matrix_descendant_source_path_across_stage_boundary() -> None:
    stage1 = astichi.build()
    stage1.add.Root(_piece("astichi_hole(body)\n"))
    stage1.add.Inner(
        _piece(
            """
            astichi_import(counter)
            result = counter + 1
            astichi_export(result)
            """
        )
    )
    stage1.Root.body.add.Inner(order=0)
    built = stage1.build()

    stage2 = astichi.build()
    stage2.add.Init(
        _piece(
            """
            astichi_keep(counter)
            counter = 10
            """
        )
    )
    stage2.add.Pipeline(built)
    stage2.assign.Pipeline.Root.Inner.counter.to().Init.counter

    namespace = _exec_emitted(stage2.build().materialize())
    assert _prefixed_values(namespace, "result") == [11]


def test_v3_identifier_matrix_forward_declared_deep_target_rejects() -> None:
    stage1 = astichi.build()
    stage1.add.Root(_piece("astichi_hole(body)\n"))
    stage1.add.Right(
        _piece(
            """
            astichi_keep(total)
            total = 20
            """
        )
    )
    stage1.Root.body.add.Right(order=0)
    built = stage1.build()

    builder = astichi.build()
    builder.add.Step(
        _piece(
            """
            astichi_import(total)
            value = total + 1
            """
        )
    )

    with pytest.raises(
        ValueError,
        match=r"assign target path cannot continue after final outer name `Pipeline\.Root`",
    ):
        builder.assign.Step.total.to().Pipeline.Root.Right.total

    builder.add.Pipeline(built)


def test_v3_keep_matrix_reused_build_pin_stays_local_to_one_instance() -> None:
    stage1 = astichi.build()
    stage1.add.Unit(_piece("value = 1\n"))
    built = stage1.build()

    stage2 = astichi.build()
    stage2.add.Pinned(built.with_keep_names(["value"]))
    stage2.add.Plain(built)
    materialized = stage2.build().materialize()
    source = materialized.emit(provenance=False)

    assert source.count("value = 1") == 1
    assert "value__astichi_scoped_" in source


def test_v3_keep_matrix_staged_build_contribution_pin_stays_inner_scope() -> None:
    stage1 = astichi.build()
    stage1.add.Unit(_piece("value = 1\n"))
    built = stage1.build()

    stage2 = astichi.build()
    stage2.add.Root(_piece("astichi_hole(body)\n"))
    stage2.add.Pinned(built.with_keep_names(["value"]))
    stage2.add.Plain(built)
    stage2.Root.body.add.Pinned(order=0)
    stage2.Root.body.add.Plain(order=1)
    materialized = stage2.build().materialize()
    source = materialized.emit(provenance=False)

    assert source.count("value = 1") == 1
    assert "value__astichi_scoped_" in source


@pytest.mark.parametrize(
    ("root_source", "insert_sources", "expected_fragment"),
    [
        (
            "result = astichi_hole(value)\n",
            ("42\n",),
            "result = 42",
        ),
        (
            "result = func(*astichi_hole(args))\n",
            ("astichi_funcargs(first_arg)\n", "astichi_funcargs(second_arg)\n"),
            "result = func(first_arg, second_arg)",
        ),
        (
            "result = func(**astichi_hole(kwargs))\n",
            ("astichi_funcargs(first=one)\n", "astichi_funcargs(second=two)\n"),
            "result = func(first=one, second=two)",
        ),
    ],
)
def test_v3_expression_variadic_matrix_stage_built_sources(
    root_source: str,
    insert_sources: tuple[str, ...],
    expected_fragment: str,
) -> None:
    stage2 = astichi.build()
    stage2.add.Root(_piece(root_source))

    target_name = "value"
    if "args" in root_source:
        target_name = "args"
    if "kwargs" in root_source:
        target_name = "kwargs"

    for index, insert_source in enumerate(insert_sources):
        stage1 = astichi.build()
        name = f"Impl{index}"
        stage1.add.Impl(_piece(insert_source))
        built = stage1.build()
        getattr(stage2.add, name)(built)
        getattr(getattr(stage2.Root, target_name).add, name)(order=index)

    source = stage2.build().materialize().emit(provenance=False)
    assert expected_fragment in source
    assert "astichi_hole" not in source
    assert "astichi_insert" not in source

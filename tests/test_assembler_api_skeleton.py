import ast
from abc import ABC
import importlib
from pathlib import Path

import pytest

import astichi
from astichi.assembler import AssemblyClient
from astichi.assembler import AssemblyContext
from astichi.assembler import AssemblyEngine
from astichi.assembler import AssemblyPlan
from astichi.assembler import BindingValue
from astichi.assembler import ComposableSource
from astichi.assembler import DescriptorQuery
from astichi.assembler import DiagnosticContext
from astichi.assembler import HoleNameSelector
from astichi.assembler import IdentifierBindingEffect
from astichi.assembler import IdentifierBindingPlanner
from astichi.assembler import IdentifierNameResolution
from astichi.assembler import IdentifierResolution
from astichi.assembler import ProducerNode
from astichi.assembler import ProducerList
from astichi.assembler import ResolvedTarget
from astichi.assembler import ScopeNode
from astichi.assembler import ScopeSelection
from astichi.assembler import ScopeLowerer
from astichi.assembler import SourceSelection
from astichi.assembler import TargetSelector
from astichi.assembler.descriptor_query_impl import PreliminaryDescriptorQuery
from astichi.assembler.engine_impl import PreliminaryAssemblyEngine
from astichi.assembler.identifier_binding_impl import PreliminaryIdentifierBindingPlanner
from astichi.assembler.plan_impl import PreliminaryAssemblyPlan
from astichi.assembler.scope_build_impl import PreliminaryScopeLowerer


ASSEMBLER_MODULES = (
    "astichi.assembler",
    "astichi.assembler.client",
    "astichi.assembler.core",
    "astichi.assembler.descriptor_query",
    "astichi.assembler.descriptor_query_impl",
    "astichi.assembler.edge",
    "astichi.assembler.engine",
    "astichi.assembler.engine_impl",
    "astichi.assembler.identifier_binding",
    "astichi.assembler.identifier_binding_impl",
    "astichi.assembler.plan",
    "astichi.assembler.plan_impl",
    "astichi.assembler.scope_build",
    "astichi.assembler.scope_build_impl",
)


def test_assembler_modules_import_without_cycles() -> None:
    for module_name in ASSEMBLER_MODULES:
        importlib.import_module(module_name)


def test_client_and_assembler_surfaces_are_abstract_classes() -> None:
    abstract_classes = (
        AssemblyClient,
        AssemblyContext,
        AssemblyEngine,
        AssemblyPlan,
        ComposableSource,
        BindingValue,
        DescriptorQuery,
        DiagnosticContext,
        IdentifierBindingPlanner,
        IdentifierResolution,
        ProducerNode,
        ProducerList,
        ScopeNode,
        ScopeLowerer,
        TargetSelector,
    )
    for cls in abstract_classes:
        assert issubclass(cls, ABC)
        with pytest.raises(TypeError):
            cls()


def test_preliminary_implementation_stubs_are_explicit_placeholders() -> None:
    with pytest.raises(NotImplementedError, match="preliminary assembler"):
        PreliminaryAssemblyEngine().assemble(None)
    with pytest.raises(NotImplementedError, match="preliminary assembler"):
        PreliminaryAssemblyPlan().set_root(None)
    with pytest.raises(NotImplementedError, match="preliminary assembler"):
        PreliminaryScopeLowerer().lower_scope(None)
    with pytest.raises(NotImplementedError, match="preliminary assembler"):
        PreliminaryDescriptorQuery().resolve_target(None, None, "Root")
    with pytest.raises(NotImplementedError, match="preliminary assembler"):
        PreliminaryIdentifierBindingPlanner().bind_identifier(None, None)


def test_l2_hole_name_selector_resolves_against_descriptor() -> None:
    root = astichi.compile("astichi_hole(body)\n")
    resolution = HoleNameSelector("body").resolve(root.describe(), "Root")

    assert isinstance(resolution, ResolvedTarget)
    assert resolution.is_resolved()
    assert resolution.address.root_instance == "Root"
    assert resolution.address.target_name == "body"


def test_l3_identifier_name_resolution_updates_edge_overlay_parts() -> None:
    source = astichi.compile("result = value__astichi_arg__\n")
    demand = source.describe().identifier_demands[0]

    effect = IdentifierNameResolution("field_name").binding_effect(demand)

    assert isinstance(effect, IdentifierBindingEffect)
    assert effect.arg_names == {"value": "field_name"}
    assert effect.keep_names == ("field_name",)
    assert effect.identifier_bindings == ()


def test_producer_selections_keep_producer_nodes_and_scope_nodes_distinct() -> None:
    class Producer(ProducerNode):
        def diagnostic_label(self) -> str:
            return "field"

    class ChildScope(ScopeNode):
        def diagnostic_label(self) -> str:
            return "getter scope"

    class Source(ComposableSource):
        def composable(self):
            raise NotImplementedError

        def diagnostic_label(self) -> str:
            return "field source"

    producer = Producer()
    source = Source()
    child_scope = ChildScope()
    target = HoleNameSelector("body")
    selections = (
        SourceSelection(source=source, target=target),
        ScopeSelection(node=child_scope, target=target),
    )

    assert producer.diagnostic_label() == "field"
    assert selections[0].source is source
    assert selections[0].target is target
    assert selections[1].node is child_scope
    assert selections[1].target is target


def test_client_owned_values_have_renderable_diagnostic_shapes() -> None:
    class Node(ScopeNode):
        def diagnostic_label(self) -> str:
            return "module"

    class Context(DiagnosticContext):
        def diagnostic_path(self) -> tuple[str, ...]:
            return ("module", "field")

        def summary(self) -> str:
            return "field producer"

    class RuntimeParameter(BindingValue):
        def expression(self) -> ast.expr:
            return ast.Name(id="default_value", ctx=ast.Load())

        def diagnostic_label(self) -> str:
            return "runtime parameter default_value"

    assert Node().diagnostic_label() == "module"
    assert Context().diagnostic_path() == ("module", "field")
    assert Context().summary() == "field producer"
    assert ast.unparse(RuntimeParameter().expression()) == "default_value"
    assert RuntimeParameter().diagnostic_label() == "runtime parameter default_value"


def test_assembler_modules_do_not_hide_cycles_with_string_annotations() -> None:
    root = Path(__file__).parents[1] / "src" / "astichi" / "assembler"
    for path in root.glob("*.py"):
        tree = ast.parse(path.read_text(), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                assert not (
                    node.module == "__future__"
                    and any(alias.name == "annotations" for alias in node.names)
                ), path
            if isinstance(node, ast.FunctionDef):
                annotations = [node.returns]
                annotations.extend(arg.annotation for arg in node.args.args)
                annotations.extend(arg.annotation for arg in node.args.kwonlyargs)
                for annotation in annotations:
                    assert not isinstance(annotation, ast.Constant) or not isinstance(
                        annotation.value,
                        str,
                    ), (path, node.name)
            if isinstance(node, ast.AnnAssign):
                assert not isinstance(node.annotation, ast.Constant) or not isinstance(
                    node.annotation.value,
                    str,
                ), path


def test_assembler_modules_do_not_use_local_imports() -> None:
    root = Path(__file__).parents[1] / "src" / "astichi" / "assembler"
    for path in root.glob("*.py"):
        tree = ast.parse(path.read_text(), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                for child in ast.walk(node):
                    assert not isinstance(child, (ast.Import, ast.ImportFrom)), (
                        path,
                        node.name,
                    )

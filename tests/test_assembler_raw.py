import ast
from abc import ABC
import importlib
from pathlib import Path

import pytest

import astichi
from astichi.assembler import ComposableResolver
from astichi.assembler import DirectComposable
from astichi.assembler import HoleNameSelector
from astichi.assembler import NamedComposable
from astichi.assembler import PlacedComposable
from astichi.assembler import ResolvedTarget
from astichi.assembler import ScopeBuildSet
from astichi.assembler import TargetSelector
from astichi.assembler import lower_scope
from astichi.model import Composable


ASSEMBLER_MODULES = (
    "astichi.assembler",
    "astichi.assembler.descriptor_query",
    "astichi.assembler.edge",
    "astichi.assembler.scope_build",
    "astichi.assembler.source",
)


def test_assembler_modules_import_without_cycles() -> None:
    for module_name in ASSEMBLER_MODULES:
        importlib.import_module(module_name)


def test_assembler_abstract_surfaces_are_abstract_classes() -> None:
    for cls in (ComposableResolver, TargetSelector):
        assert issubclass(cls, ABC)
        with pytest.raises(TypeError):
            cls()


def test_hole_name_selector_resolves_against_descriptor() -> None:
    root = astichi.compile("astichi_hole(body)\n")
    resolution = HoleNameSelector("body").resolve(root.describe(), "Root")

    assert isinstance(resolution, ResolvedTarget)
    assert resolution.is_resolved()
    assert resolution.address.root_instance == "Root"
    assert resolution.address.target_name == "body"


def test_lower_scope_builds_named_placement_into_target() -> None:
    root = NamedComposable(
        name="Root",
        resolver=DirectComposable(astichi.compile("astichi_hole(body)\n")),
    )
    step = NamedComposable(
        name="Step",
        resolver=DirectComposable(astichi.compile("result = 1\n")),
    )

    built = lower_scope(
        ScopeBuildSet(
            root=root,
            placements=(
                PlacedComposable(
                    instance=step,
                    target=HoleNameSelector("body"),
                ),
            ),
        )
    )

    assert built.materialize().emit(provenance=False) == "result = 1\n"


def test_named_composable_name_is_independent_of_lazy_resolution() -> None:
    calls: list[str] = []

    class LazyStep(ComposableResolver):
        def resolve(self) -> Composable:
            calls.append("resolve")
            return astichi.compile("value = 1\n")

    root = NamedComposable(
        name="Root",
        resolver=DirectComposable(astichi.compile("astichi_hole(body)\n")),
    )
    step = NamedComposable(name="Step", resolver=LazyStep())
    placement = PlacedComposable(
        instance=step,
        target=HoleNameSelector("body"),
    )

    assert step.name == "Step"
    assert calls == []

    lower_scope(ScopeBuildSet(root=root, placements=(placement,)))

    assert calls == ["resolve"]


def test_conflicting_named_composable_instances_reject() -> None:
    root = NamedComposable(
        name="Root",
        resolver=DirectComposable(
            astichi.compile("astichi_hole(first)\nastichi_hole(second)\n")
        ),
    )
    first = NamedComposable(
        name="Step",
        resolver=DirectComposable(astichi.compile("first = 1\n")),
    )
    second = NamedComposable(
        name="Step",
        resolver=DirectComposable(astichi.compile("second = 2\n")),
    )

    with pytest.raises(ValueError, match="conflicting named composable"):
        lower_scope(
            ScopeBuildSet(
                root=root,
                placements=(
                    PlacedComposable(first, HoleNameSelector("first")),
                    PlacedComposable(second, HoleNameSelector("second")),
                ),
            )
        )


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

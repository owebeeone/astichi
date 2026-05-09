"""Raw lowering from assembler placements to the existing Astichi builder."""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import TypeVar

from astichi.builder import build
from astichi.builder.handles import BuilderHandle
from astichi.model import Composable

from astichi.assembler.source import NamedComposable
from astichi.assembler.source import PlacedComposable

Value = TypeVar("Value")


@dataclass(frozen=True)
class ScopeBuildSet:
    """Exact selected inputs for one scope builder execution."""

    root: NamedComposable
    placements: tuple[PlacedComposable, ...]


def _optional_mapping(values: Mapping[str, Value]) -> dict[str, Value] | None:
    if values:
        return dict(values)
    return None


def _optional_tuple(values: tuple[str, ...]) -> tuple[str, ...] | None:
    if values:
        return values
    return None


def _add_named_composable(
    builder: BuilderHandle,
    named: NamedComposable,
    resolved: Composable,
) -> None:
    builder.add(
        named.name,
        resolved,
        arg_names=_optional_mapping(named.arg_names),
        keep_names=_optional_tuple(named.keep_names),
    )


def _add_placement_edge(
    builder: BuilderHandle,
    *,
    root: NamedComposable,
    root_composable: Composable,
    placement: PlacedComposable,
) -> None:
    resolved_target = placement.target.resolve(
        root_composable.describe(),
        root.name,
    ).require_resolved()
    overlay = placement.overlay
    builder.target(resolved_target.address).add(
        placement.instance.name,
        order=placement.order,
        arg_names=_optional_mapping(overlay.arg_names),
        keep_names=_optional_tuple(overlay.keep_names),
        bind=_optional_mapping(overlay.bind),
    )


def lower_scope(build_set: ScopeBuildSet) -> Composable:
    """Lower one scope build set through the existing Astichi builder."""

    builder = build()

    root_composable = build_set.root.resolve()
    _add_named_composable(builder, build_set.root, root_composable)

    named_instances: dict[str, NamedComposable] = {build_set.root.name: build_set.root}
    for placement in build_set.placements:
        named = placement.instance
        existing = named_instances.get(named.name)
        if existing is not None:
            if existing != named:
                raise ValueError(f"conflicting named composable {named.name!r}")
            continue
        resolved = named.resolve()
        _add_named_composable(builder, named, resolved)
        named_instances[named.name] = named

    for placement in build_set.placements:
        _add_placement_edge(
            builder,
            root=build_set.root,
            root_composable=root_composable,
            placement=placement,
        )

    return builder.build()


__all__ = [
    "ScopeBuildSet",
    "lower_scope",
]

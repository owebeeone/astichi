"""Named composable sources and explicit placements."""

from abc import ABC
from abc import abstractmethod
from collections.abc import Mapping
from dataclasses import dataclass
from dataclasses import field

from astichi.assembler.descriptor_query import TargetSelector
from astichi.assembler.edge import EdgeOverlay
from astichi.model import Composable


class ComposableResolver(ABC):
    """Lazy producer of one Astichi composable."""

    @abstractmethod
    def resolve(self) -> Composable:
        """Return the composable for one builder instance."""


@dataclass(frozen=True)
class DirectComposable(ComposableResolver):
    """Resolver for an already available composable."""

    composable: Composable

    def resolve(self) -> Composable:
        return self.composable


@dataclass(frozen=True)
class NamedComposable:
    """Composable resolver plus the builder instance name it should use."""

    name: str
    resolver: ComposableResolver
    arg_names: Mapping[str, str] = field(default_factory=dict)
    keep_names: tuple[str, ...] = ()

    def resolve(self) -> Composable:
        return self.resolver.resolve()


@dataclass(frozen=True)
class PlacedComposable:
    """Named composable plus the target where it should be inserted."""

    instance: NamedComposable
    target: TargetSelector
    order: int = 0
    overlay: EdgeOverlay = field(default_factory=EdgeOverlay)


__all__ = [
    "ComposableResolver",
    "DirectComposable",
    "NamedComposable",
    "PlacedComposable",
]

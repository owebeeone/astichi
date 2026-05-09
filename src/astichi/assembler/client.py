"""Client-side raw assembler contracts and input data."""

from abc import ABC
from abc import abstractmethod
from collections.abc import Mapping
from dataclasses import dataclass
from dataclasses import field
from typing import Never
from typing import Self

from astichi.model import Composable
from astichi.model import ComposableDescription
from astichi.model import ComposableHole
from astichi.model import TargetAddress


ExternalBindValue = type(None) | bool | int | float | str | tuple | list | dict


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


class TargetResolution(ABC):
    """Result of resolving a target selector against a composable description."""

    @abstractmethod
    def is_resolved(self) -> bool:
        """Return whether this result contains a usable target."""

    @abstractmethod
    def require_resolved(self) -> Self:
        """Return this result or raise an error."""


@dataclass(frozen=True)
class ResolvedTarget(TargetResolution):
    """Resolved target hole and builder address."""

    hole: ComposableHole
    address: TargetAddress

    def is_resolved(self) -> bool:
        return True

    def require_resolved(self) -> Self:
        return self


@dataclass(frozen=True)
class MissingTarget(TargetResolution):
    """Target selector did not match any descriptor target."""

    requested_name: str

    def is_resolved(self) -> bool:
        return False

    def require_resolved(self) -> Never:
        raise ValueError(f"missing assembler target {self.requested_name!r}")


@dataclass(frozen=True)
class AmbiguousTarget(TargetResolution):
    """Target selector matched more than one descriptor target."""

    requested_name: str
    matches: tuple[ComposableHole, ...]

    def is_resolved(self) -> bool:
        return False

    def require_resolved(self) -> Never:
        raise ValueError(
            f"ambiguous assembler target {self.requested_name!r}: "
            f"{len(self.matches)} matches"
        )


class TargetSelector(ABC):
    """Client-selected structural target inside a composable description."""

    @abstractmethod
    def resolve(
        self,
        description: ComposableDescription,
        root_instance: str,
    ) -> TargetResolution:
        """Resolve this selector against a description."""


@dataclass(frozen=True)
class EdgeOverlay:
    """Edge-local specialization applied when a named source is inserted."""

    bind: Mapping[str, ExternalBindValue] = field(default_factory=dict)
    arg_names: Mapping[str, str] = field(default_factory=dict)
    keep_names: tuple[str, ...] = ()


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
    "AmbiguousTarget",
    "ComposableResolver",
    "DirectComposable",
    "EdgeOverlay",
    "ExternalBindValue",
    "MissingTarget",
    "NamedComposable",
    "PlacedComposable",
    "ResolvedTarget",
    "TargetResolution",
    "TargetSelector",
]

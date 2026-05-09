"""Descriptor target resolution for raw assembler placements."""

from abc import ABC
from abc import abstractmethod
from dataclasses import dataclass
from typing import Never
from typing import Self

from astichi.model import ComposableDescription
from astichi.model import ComposableHole
from astichi.model import TargetAddress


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
class HoleNameSelector(TargetSelector):
    """Selector for a uniquely named hole."""

    name: str

    def resolve(
        self,
        description: ComposableDescription,
        root_instance: str,
    ) -> TargetResolution:
        matches = description.holes_named(self.name)
        if not matches:
            return MissingTarget(self.name)
        if len(matches) > 1:
            return AmbiguousTarget(self.name, matches)
        hole = matches[0]
        return ResolvedTarget(
            hole=hole,
            address=hole.address.with_root_instance(root_instance),
        )


@dataclass(frozen=True)
class TargetAddressSelector(TargetSelector):
    """Selector for an exact descriptor target address."""

    address: TargetAddress

    def resolve(
        self,
        description: ComposableDescription,
        root_instance: str,
    ) -> TargetResolution:
        resolved_address = self.address.with_root_instance(root_instance)
        for hole in description.holes:
            if hole.address.with_root_instance(root_instance) == resolved_address:
                return ResolvedTarget(hole=hole, address=resolved_address)
        return MissingTarget(resolved_address.target_name)


__all__ = [
    "AmbiguousTarget",
    "HoleNameSelector",
    "MissingTarget",
    "ResolvedTarget",
    "TargetAddressSelector",
    "TargetResolution",
    "TargetSelector",
]

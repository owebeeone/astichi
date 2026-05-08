"""Descriptor query and compatibility interfaces for assembler planning."""

from abc import ABC
from abc import abstractmethod
from dataclasses import dataclass
from typing import Never
from typing import Self

from astichi.assembler.core import DiagnosticContext
from astichi.assembler.edge import EdgeOverlay
from astichi.model import ComposableDescription
from astichi.model import ComposableHole
from astichi.model import ProductionDescriptor
from astichi.model import TargetAddress


class TargetResolution(ABC):
    """Result of resolving a target selector against a composable description."""

    @abstractmethod
    def is_resolved(self) -> bool:
        """Return whether this result contains a usable target."""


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
    diagnostic: DiagnosticContext | None = None

    def is_resolved(self) -> bool:
        return False

    def require_resolved(self) -> Never:
        raise ValueError(f"missing assembler target {self.requested_name!r}")


@dataclass(frozen=True)
class AmbiguousTarget(TargetResolution):
    """Target selector matched more than one descriptor target."""

    requested_name: str
    matches: tuple[ComposableHole, ...]
    diagnostic: DiagnosticContext | None = None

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
        diagnostic: DiagnosticContext | None = None,
    ) -> TargetResolution:
        """Resolve this selector against a description."""


@dataclass(frozen=True)
class HoleNameSelector(TargetSelector):
    """Preliminary selector for a uniquely named hole."""

    name: str

    def resolve(
        self,
        description: ComposableDescription,
        root_instance: str,
        diagnostic: DiagnosticContext | None = None,
    ) -> TargetResolution:
        matches = description.holes_named(self.name)
        if not matches:
            return MissingTarget(self.name, diagnostic=diagnostic)
        if len(matches) > 1:
            return AmbiguousTarget(self.name, matches, diagnostic=diagnostic)
        hole = matches[0]
        return ResolvedTarget(
            hole=hole,
            address=hole.address.with_root_instance(root_instance),
        )


class CompatibilityVerdict(ABC):
    """Structured source/target compatibility result."""

    @abstractmethod
    def is_accepted(self) -> bool:
        """Return whether the compatibility check accepted the source."""


@dataclass(frozen=True)
class AcceptedCompatibility(CompatibilityVerdict):
    """Source can satisfy the resolved target."""

    production: ProductionDescriptor

    def is_accepted(self) -> bool:
        return True

    def require_accepted(self) -> Self:
        return self


@dataclass(frozen=True)
class RejectedCompatibility(CompatibilityVerdict):
    """Source cannot satisfy the resolved target."""

    reason: str
    diagnostic: DiagnosticContext | None = None

    def is_accepted(self) -> bool:
        return False

    def require_accepted(self) -> Never:
        raise ValueError(self.reason)


class OverlayValidation(ABC):
    """Structured validation result for edge-local overlay data."""

    @abstractmethod
    def is_accepted(self) -> bool:
        """Return whether the overlay is valid for the source."""


@dataclass(frozen=True)
class AcceptedOverlay(OverlayValidation):
    """Overlay is valid for the source description."""

    def is_accepted(self) -> bool:
        return True

    def require_accepted(self) -> Self:
        return self


@dataclass(frozen=True)
class RejectedOverlay(OverlayValidation):
    """Overlay is invalid for the source description."""

    reason: str
    diagnostic: DiagnosticContext | None = None

    def is_accepted(self) -> bool:
        return False

    def require_accepted(self) -> Never:
        raise ValueError(self.reason)


class DescriptorQuery(ABC):
    """L2 descriptor query and compatibility API."""

    @abstractmethod
    def resolve_target(
        self,
        description: ComposableDescription,
        selector: TargetSelector,
        root_instance: str,
        diagnostic: DiagnosticContext | None = None,
    ) -> TargetResolution:
        """Resolve a client target selector against a description."""

    @abstractmethod
    def check_source_for_target(
        self,
        source: ComposableDescription,
        target: ResolvedTarget,
        diagnostic: DiagnosticContext | None = None,
    ) -> CompatibilityVerdict:
        """Check whether a source description can satisfy a target."""

    @abstractmethod
    def validate_overlay(
        self,
        source: ComposableDescription,
        overlay: EdgeOverlay,
        diagnostic: DiagnosticContext | None = None,
    ) -> OverlayValidation:
        """Validate edge overlay values against source demands."""


__all__ = [
    "AcceptedCompatibility",
    "AcceptedOverlay",
    "AmbiguousTarget",
    "CompatibilityVerdict",
    "DescriptorQuery",
    "HoleNameSelector",
    "MissingTarget",
    "OverlayValidation",
    "RejectedCompatibility",
    "RejectedOverlay",
    "ResolvedTarget",
    "TargetResolution",
    "TargetSelector",
]

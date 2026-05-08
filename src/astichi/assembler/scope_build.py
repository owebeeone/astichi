"""Per-scope builder lowering API."""

from abc import ABC
from abc import abstractmethod
from dataclasses import dataclass
from dataclasses import field

from astichi.assembler.client import ComposableSource
from astichi.assembler.core import DiagnosticContext
from astichi.assembler.descriptor_query import ResolvedTarget
from astichi.assembler.edge import EdgeOverlay
from astichi.assembler.identifier_binding import IdentifierBindingPlan
from astichi.model import Composable


@dataclass(frozen=True)
class ScopeSource:
    """Named source composable available inside one scope build."""

    instance: str
    source: ComposableSource
    diagnostic: DiagnosticContext | None = None


@dataclass(frozen=True)
class ScopePlacement:
    """One additive edge into a resolved target."""

    source_instance: str
    target: ResolvedTarget
    order: int
    overlay: EdgeOverlay = field(default_factory=EdgeOverlay)
    identifier_bindings: tuple[IdentifierBindingPlan, ...] = ()
    diagnostic: DiagnosticContext | None = None


@dataclass(frozen=True)
class ScopeBuildSet:
    """Exact selected inputs for one scope builder execution."""

    root: ComposableSource
    root_instance: str
    sources: tuple[ScopeSource, ...]
    placements: tuple[ScopePlacement, ...]
    diagnostic: DiagnosticContext | None = None


class ScopeLowerer(ABC):
    """L1 API for lowering one selected scope to an Astichi composable."""

    @abstractmethod
    def lower_scope(self, build_set: ScopeBuildSet) -> Composable:
        """Lower one selected scope build set through the Astichi builder."""


__all__ = [
    "ScopeBuildSet",
    "ScopeLowerer",
    "ScopePlacement",
    "ScopeSource",
]

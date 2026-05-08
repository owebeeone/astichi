"""Assembler scope-tree plan interfaces and data."""

from abc import ABC
from abc import abstractmethod
from dataclasses import dataclass

from astichi.assembler.client import AssemblyContext
from astichi.assembler.client import ComposableSource
from astichi.assembler.client import ProducerList
from astichi.assembler.core import DiagnosticContext
from astichi.assembler.core import ScopeNode
from astichi.assembler.descriptor_query import ResolvedTarget
from astichi.assembler.edge import EdgeOverlay
from astichi.assembler.identifier_binding import IdentifierBindingPlan
from astichi.model import Composable


@dataclass(frozen=True, eq=False)
class ScopePlan:
    """One node in the expanded assembler scope tree."""

    node: ScopeNode
    context: AssemblyContext
    root: ComposableSource
    root_instance: str
    producer_lists: tuple[ProducerList, ...]
    diagnostic: DiagnosticContext | None = None


@dataclass(frozen=True)
class ChildScopeResult:
    """Selected source that resolves to a child scope's built composable."""

    scope: ScopePlan


SelectedSource = ComposableSource | ChildScopeResult


@dataclass(frozen=True)
class Contribution:
    """One selected source placement in the owning scope."""

    source: SelectedSource
    target: ResolvedTarget
    order: int
    overlay: EdgeOverlay
    identifier_bindings: tuple[IdentifierBindingPlan, ...] = ()
    diagnostic: DiagnosticContext | None = None


class AssemblyPlan(ABC):
    """Selected scope tree for one requested artifact."""

    @abstractmethod
    def set_root(self, scope: ScopePlan) -> None:
        """Set the root scope of this plan."""

    @abstractmethod
    def add_child_scope(self, parent: ScopePlan, child: ScopePlan) -> None:
        """Attach a child scope to a parent scope."""

    @abstractmethod
    def add_contribution(
        self,
        scope: ScopePlan,
        contribution: Contribution,
    ) -> None:
        """Store a contribution on its owning scope."""

    @abstractmethod
    def children_of(self, scope: ScopePlan) -> tuple[ScopePlan, ...]:
        """Return child scopes in tree order."""

    @abstractmethod
    def contributions_for_scope(
        self,
        scope: ScopePlan,
    ) -> tuple[Contribution, ...]:
        """Return contributions owned by one scope."""

    @abstractmethod
    def instance_name_for(self, scope: ScopePlan, contribution: Contribution) -> str:
        """Return the builder instance name for a contribution in a scope."""

    @abstractmethod
    def store_result(self, scope: ScopePlan, result: Composable) -> None:
        """Store the built composable for a scope."""

    @abstractmethod
    def result_for(self, scope: ScopePlan) -> Composable:
        """Return the built composable for a scope."""


__all__ = [
    "AssemblyPlan",
    "ChildScopeResult",
    "Contribution",
    "ScopePlan",
    "SelectedSource",
]

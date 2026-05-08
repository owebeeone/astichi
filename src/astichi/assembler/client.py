"""Client-side assembler API contracts."""

from abc import ABC
from abc import abstractmethod
from dataclasses import dataclass

from astichi.assembler.core import BindingValue
from astichi.assembler.core import DiagnosticContext
from astichi.assembler.core import ProducerNode
from astichi.assembler.core import ScopeNode
from astichi.assembler.descriptor_query import TargetSelector
from astichi.assembler.identifier_binding import IdentifierResolution
from astichi.model import Composable
from astichi.model import ExternalBindDescriptor
from astichi.model import IdentifierDemandDescriptor


class ComposableSource(ABC):
    """Client-selected source that can provide an Astichi composable."""

    @abstractmethod
    def composable(self) -> Composable:
        """Return the selected Astichi composable."""

    @abstractmethod
    def diagnostic_label(self) -> str:
        """Return a stable human-readable source label for diagnostics."""


class AssemblyContext(ABC):
    """Hierarchical client context for resolving demands."""

    @abstractmethod
    def resolve_binding_value(self, demand: ExternalBindDescriptor) -> BindingValue:
        """Resolve an external-bind demand to client-classified binding material."""

    @abstractmethod
    def resolve_identifier(
        self,
        demand: IdentifierDemandDescriptor,
    ) -> IdentifierResolution:
        """Resolve an identifier demand to name or descriptor binding material."""


@dataclass(frozen=True)
class SourceSelection:
    """Producer selection that contributes a composable source."""

    source: ComposableSource
    target: TargetSelector
    diagnostic: DiagnosticContext | None = None


@dataclass(frozen=True)
class ScopeSelection:
    """Producer selection that contributes a child scope."""

    node: ScopeNode
    target: TargetSelector
    diagnostic: DiagnosticContext | None = None


ProducerSelection = SourceSelection | ScopeSelection


class ProducerList(ABC):
    """Client-owned source of producer nodes for one scope."""

    @abstractmethod
    def nodes(self, context: AssemblyContext) -> tuple[ProducerNode, ...]:
        """Return producer nodes visible in this context."""

    @abstractmethod
    def produce(
        self,
        node: ProducerNode,
        context: AssemblyContext,
    ) -> tuple[ProducerSelection, ...]:
        """Select zero or more contributions for one producer node."""


@dataclass(frozen=True)
class ScopeDefinition:
    """Client-provided data needed to create one scope plan."""

    root: ComposableSource
    root_instance: str
    producer_lists: tuple[ProducerList, ...]
    diagnostic: DiagnosticContext | None = None


class AssemblyClient(ABC):
    """Client API consumed by the assembler expansion engine."""

    @abstractmethod
    def create_scope_context(
        self,
        node: ScopeNode,
        parent_context: AssemblyContext | None,
    ) -> AssemblyContext:
        """Create the hierarchical context for a scope node."""

    @abstractmethod
    def create_producer_context(
        self,
        node: ProducerNode,
        parent_context: AssemblyContext,
    ) -> AssemblyContext:
        """Create the hierarchical context for a producer node."""

    @abstractmethod
    def scope_definition(
        self,
        node: ScopeNode,
        context: AssemblyContext,
    ) -> ScopeDefinition:
        """Return the scope definition for a scope node."""


__all__ = [
    "AssemblyClient",
    "AssemblyContext",
    "ComposableSource",
    "ProducerList",
    "ProducerSelection",
    "ScopeSelection",
    "SourceSelection",
    "ScopeDefinition",
]

"""Descriptor-aware identifier binding interfaces for assembler planning."""

from abc import ABC
from abc import abstractmethod
from collections.abc import Mapping
from dataclasses import dataclass
from dataclasses import field

from astichi.assembler.core import DiagnosticContext
from astichi.model import IdentifierDemandDescriptor
from astichi.model import IdentifierSupplyDescriptor


@dataclass(frozen=True)
class IdentifierSupplyRef:
    """Descriptor-selected identifier supply on a target instance."""

    target_instance: str
    supply: IdentifierSupplyDescriptor
    diagnostic: DiagnosticContext | None = None


@dataclass(frozen=True)
class IdentifierBindingPlan:
    """Plan to bind one source demand to one selected supply."""

    demand: IdentifierDemandDescriptor
    supply: IdentifierSupplyRef
    diagnostic: DiagnosticContext | None = None


@dataclass(frozen=True)
class IdentifierBindingEffect:
    """Edge-local identifier bindings produced for one identifier demand."""

    arg_names: Mapping[str, str] = field(default_factory=dict)
    keep_names: tuple[str, ...] = ()
    identifier_bindings: tuple[IdentifierBindingPlan, ...] = ()


class IdentifierResolution(ABC):
    """Demand-specific resolution for an identifier descriptor."""

    @abstractmethod
    def binding_effect(
        self,
        demand: IdentifierDemandDescriptor,
    ) -> IdentifierBindingEffect:
        """Return the edge-local binding effect for this demand."""


@dataclass(frozen=True)
class IdentifierNameResolution(IdentifierResolution):
    """Resolve a demand to a concrete Python identifier spelling."""

    python_name: str
    keep: bool = True

    def binding_effect(
        self,
        demand: IdentifierDemandDescriptor,
    ) -> IdentifierBindingEffect:
        keep_names = (self.python_name,) if self.keep else ()
        return IdentifierBindingEffect(
            arg_names={demand.name: self.python_name},
            keep_names=keep_names,
        )


@dataclass(frozen=True)
class IdentifierSupplyResolution(IdentifierResolution):
    """Resolve a demand to a descriptor-selected supply."""

    supply: IdentifierSupplyRef

    def binding_effect(
        self,
        demand: IdentifierDemandDescriptor,
    ) -> IdentifierBindingEffect:
        return IdentifierBindingEffect(
            identifier_bindings=(
                IdentifierBindingPlan(
                    demand=demand,
                    supply=self.supply,
                    diagnostic=self.supply.diagnostic,
                ),
            )
        )


class IdentifierBindingPlanner(ABC):
    """L3 descriptor-aware identifier binding API."""

    @abstractmethod
    def bind_identifier(
        self,
        demand: IdentifierDemandDescriptor,
        supply: IdentifierSupplyRef,
        diagnostic: DiagnosticContext | None = None,
    ) -> IdentifierBindingPlan:
        """Create a direct identifier binding plan."""


__all__ = [
    "IdentifierBindingEffect",
    "IdentifierBindingPlan",
    "IdentifierBindingPlanner",
    "IdentifierNameResolution",
    "IdentifierResolution",
    "IdentifierSupplyRef",
    "IdentifierSupplyResolution",
]

"""Preliminary identifier-binding implementation stubs."""

from astichi.assembler.core import DiagnosticContext
from astichi.assembler.identifier_binding import IdentifierBindingPlan
from astichi.assembler.identifier_binding import IdentifierBindingPlanner
from astichi.assembler.identifier_binding import IdentifierSupplyRef
from astichi.model import IdentifierDemandDescriptor


class PreliminaryIdentifierBindingPlanner(IdentifierBindingPlanner):
    """Preliminary only: direct identifier binding semantics are still under design."""

    def bind_identifier(
        self,
        demand: IdentifierDemandDescriptor,
        supply: IdentifierSupplyRef,
        diagnostic: DiagnosticContext | None = None,
    ) -> IdentifierBindingPlan:
        raise NotImplementedError("preliminary assembler identifier binding")


__all__ = ["PreliminaryIdentifierBindingPlanner"]

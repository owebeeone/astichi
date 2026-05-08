"""Preliminary descriptor-query implementation stubs."""

from astichi.assembler.core import DiagnosticContext
from astichi.assembler.descriptor_query import CompatibilityVerdict
from astichi.assembler.descriptor_query import DescriptorQuery
from astichi.assembler.descriptor_query import OverlayValidation
from astichi.assembler.descriptor_query import ResolvedTarget
from astichi.assembler.descriptor_query import TargetResolution
from astichi.assembler.descriptor_query import TargetSelector
from astichi.assembler.edge import EdgeOverlay
from astichi.model import ComposableDescription


class PreliminaryDescriptorQuery(DescriptorQuery):
    """Preliminary only: exact descriptor-query semantics are still under design."""

    def resolve_target(
        self,
        description: ComposableDescription,
        selector: TargetSelector,
        root_instance: str,
        diagnostic: DiagnosticContext | None = None,
    ) -> TargetResolution:
        raise NotImplementedError("preliminary assembler descriptor query")

    def check_source_for_target(
        self,
        source: ComposableDescription,
        target: ResolvedTarget,
        diagnostic: DiagnosticContext | None = None,
    ) -> CompatibilityVerdict:
        raise NotImplementedError("preliminary assembler compatibility query")

    def validate_overlay(
        self,
        source: ComposableDescription,
        overlay: EdgeOverlay,
        diagnostic: DiagnosticContext | None = None,
    ) -> OverlayValidation:
        raise NotImplementedError("preliminary assembler overlay validation")


__all__ = ["PreliminaryDescriptorQuery"]

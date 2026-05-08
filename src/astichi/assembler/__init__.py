"""Assembler planning interfaces for data-driven Astichi composition."""

from astichi.assembler.client import AssemblyClient
from astichi.assembler.client import AssemblyContext
from astichi.assembler.client import ComposableSource
from astichi.assembler.client import ProducerList
from astichi.assembler.client import ProducerSelection
from astichi.assembler.client import ScopeSelection
from astichi.assembler.client import ScopeDefinition
from astichi.assembler.client import SourceSelection
from astichi.assembler.core import BindingValue
from astichi.assembler.core import DiagnosticContext
from astichi.assembler.core import ProducerNode
from astichi.assembler.core import ScopeNode
from astichi.assembler.descriptor_query import AcceptedCompatibility
from astichi.assembler.descriptor_query import AcceptedOverlay
from astichi.assembler.descriptor_query import AmbiguousTarget
from astichi.assembler.descriptor_query import CompatibilityVerdict
from astichi.assembler.descriptor_query import DescriptorQuery
from astichi.assembler.descriptor_query import HoleNameSelector
from astichi.assembler.descriptor_query import MissingTarget
from astichi.assembler.descriptor_query import OverlayValidation
from astichi.assembler.descriptor_query import RejectedCompatibility
from astichi.assembler.descriptor_query import RejectedOverlay
from astichi.assembler.descriptor_query import ResolvedTarget
from astichi.assembler.descriptor_query import TargetResolution
from astichi.assembler.descriptor_query import TargetSelector
from astichi.assembler.edge import EdgeOverlay
from astichi.assembler.engine import AssemblyEngine
from astichi.assembler.identifier_binding import IdentifierBindingPlan
from astichi.assembler.identifier_binding import IdentifierBindingEffect
from astichi.assembler.identifier_binding import IdentifierBindingPlanner
from astichi.assembler.identifier_binding import IdentifierNameResolution
from astichi.assembler.identifier_binding import IdentifierResolution
from astichi.assembler.identifier_binding import IdentifierSupplyRef
from astichi.assembler.identifier_binding import IdentifierSupplyResolution
from astichi.assembler.plan import AssemblyPlan
from astichi.assembler.plan import ChildScopeResult
from astichi.assembler.plan import Contribution
from astichi.assembler.plan import ScopePlan
from astichi.assembler.plan import SelectedSource
from astichi.assembler.scope_build import ScopeBuildSet
from astichi.assembler.scope_build import ScopeLowerer
from astichi.assembler.scope_build import ScopePlacement
from astichi.assembler.scope_build import ScopeSource

__all__ = [
    "AcceptedCompatibility",
    "AcceptedOverlay",
    "AmbiguousTarget",
    "AssemblyClient",
    "AssemblyContext",
    "AssemblyEngine",
    "AssemblyPlan",
    "BindingValue",
    "ChildScopeResult",
    "CompatibilityVerdict",
    "ComposableSource",
    "Contribution",
    "DescriptorQuery",
    "DiagnosticContext",
    "EdgeOverlay",
    "HoleNameSelector",
    "IdentifierBindingPlan",
    "IdentifierBindingEffect",
    "IdentifierBindingPlanner",
    "IdentifierNameResolution",
    "IdentifierResolution",
    "IdentifierSupplyRef",
    "IdentifierSupplyResolution",
    "MissingTarget",
    "OverlayValidation",
    "ProducerNode",
    "ProducerList",
    "ProducerSelection",
    "RejectedCompatibility",
    "RejectedOverlay",
    "ResolvedTarget",
    "ScopeBuildSet",
    "ScopeDefinition",
    "ScopeLowerer",
    "ScopeNode",
    "ScopePlacement",
    "ScopePlan",
    "ScopeSource",
    "SelectedSource",
    "ScopeSelection",
    "SourceSelection",
    "TargetResolution",
    "TargetSelector",
]

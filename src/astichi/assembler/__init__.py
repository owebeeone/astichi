"""Raw assembler primitives for data-driven Astichi composition."""

from astichi.assembler.descriptor_query import AmbiguousTarget
from astichi.assembler.descriptor_query import HoleNameSelector
from astichi.assembler.descriptor_query import MissingTarget
from astichi.assembler.descriptor_query import ResolvedTarget
from astichi.assembler.descriptor_query import TargetAddressSelector
from astichi.assembler.descriptor_query import TargetResolution
from astichi.assembler.descriptor_query import TargetSelector
from astichi.assembler.edge import EdgeOverlay
from astichi.assembler.edge import ExternalBindValue
from astichi.assembler.scope_build import ScopeBuildSet
from astichi.assembler.scope_build import lower_scope
from astichi.assembler.source import ComposableResolver
from astichi.assembler.source import DirectComposable
from astichi.assembler.source import NamedComposable
from astichi.assembler.source import PlacedComposable

__all__ = [
    "AmbiguousTarget",
    "ComposableResolver",
    "DirectComposable",
    "EdgeOverlay",
    "ExternalBindValue",
    "HoleNameSelector",
    "MissingTarget",
    "NamedComposable",
    "PlacedComposable",
    "ResolvedTarget",
    "ScopeBuildSet",
    "TargetAddressSelector",
    "TargetResolution",
    "TargetSelector",
    "lower_scope",
]

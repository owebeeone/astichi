"""Assembler edge overlay contracts."""

from collections.abc import Mapping
from dataclasses import dataclass
from dataclasses import field

from astichi.assembler.core import BindingValue


@dataclass(frozen=True)
class EdgeOverlay:
    """Edge-local specialization applied when a source is inserted."""

    bind: Mapping[str, BindingValue] = field(default_factory=dict)
    arg_names: Mapping[str, str] = field(default_factory=dict)
    keep_names: tuple[str, ...] = ()


__all__ = ["EdgeOverlay"]

"""Assembler edge overlay data."""

from collections.abc import Mapping
from dataclasses import dataclass
from dataclasses import field


ExternalBindValue = type(None) | bool | int | float | str | tuple | list | dict


@dataclass(frozen=True)
class EdgeOverlay:
    """Edge-local specialization applied when a named source is inserted."""

    bind: Mapping[str, ExternalBindValue] = field(default_factory=dict)
    arg_names: Mapping[str, str] = field(default_factory=dict)
    keep_names: tuple[str, ...] = ()


__all__ = [
    "EdgeOverlay",
    "ExternalBindValue",
]

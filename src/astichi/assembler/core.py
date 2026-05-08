"""Leaf contracts shared by the assembler API."""

import ast
from abc import ABC
from abc import abstractmethod


class ScopeNode(ABC):
    """Client-owned data node used to create one assembler scope."""

    @abstractmethod
    def diagnostic_label(self) -> str:
        """Return a stable human-readable label for diagnostics."""


class ProducerNode(ABC):
    """Client-owned data node processed by a producer list."""

    @abstractmethod
    def diagnostic_label(self) -> str:
        """Return a stable human-readable label for diagnostics."""


class DiagnosticContext(ABC):
    """Client-owned diagnostic context carried through assembler errors."""

    @abstractmethod
    def diagnostic_path(self) -> tuple[str, ...]:
        """Return the client-rendered diagnostic path for this context."""

    @abstractmethod
    def summary(self) -> str:
        """Return a compact diagnostic summary for this context."""


class BindingValue(ABC):
    """Client-classified value that can satisfy an Astichi external bind."""

    @abstractmethod
    def expression(self) -> ast.expr:
        """Return the Python expression to use for the external bind."""

    @abstractmethod
    def diagnostic_label(self) -> str:
        """Return a stable human-readable label for diagnostics."""


__all__ = [
    "BindingValue",
    "DiagnosticContext",
    "ProducerNode",
    "ScopeNode",
]

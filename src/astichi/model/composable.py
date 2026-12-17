"""Composable interface for Astichi."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import ast

    from astichi.materialize.bindings import BindingSnapshot
    from astichi.model.descriptors import ComposableDescription


class Composable(ABC):
    """Abstract semantic carrier for Astichi composition."""

    @abstractmethod
    def emit(self, *, provenance: bool = True) -> str:
        """Emit source text for this composable."""

    @abstractmethod
    def emit_commented(self) -> str:
        """Emit final source with astichi comments rendered as Python comments."""

    @abstractmethod
    def to_executable_ast(self) -> "ast.Module":
        """Return a caller-owned executable AST for this composable."""

    def binding_snapshot(self) -> BindingSnapshot:
        """Materialize with occurrence-level binding evidence when available."""
        raise NotImplementedError("this composable does not expose binding evidence")

    @abstractmethod
    def materialize(self) -> object:
        """Materialize this composable into a runnable/emittable artifact."""

    @abstractmethod
    def describe(self) -> "ComposableDescription":
        """Return immutable public composition metadata for this composable."""

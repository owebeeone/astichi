"""Top-level assembler orchestration interface."""

from abc import ABC
from abc import abstractmethod

from astichi.assembler.core import ScopeNode
from astichi.model import Composable


class AssemblyEngine(ABC):
    """Tree-shaped assembler orchestration API."""

    @abstractmethod
    def assemble(self, root: ScopeNode) -> Composable:
        """Assemble one root scope node into an Astichi composable."""


__all__ = ["AssemblyEngine"]

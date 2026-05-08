"""Preliminary assembler orchestration implementation stubs."""

from astichi.assembler.core import ScopeNode
from astichi.assembler.engine import AssemblyEngine
from astichi.model import Composable


class PreliminaryAssemblyEngine(AssemblyEngine):
    """Preliminary only: tree-shaped assembler orchestration is still under design."""

    def assemble(self, root: ScopeNode) -> Composable:
        raise NotImplementedError("preliminary assembler engine")


__all__ = ["PreliminaryAssemblyEngine"]

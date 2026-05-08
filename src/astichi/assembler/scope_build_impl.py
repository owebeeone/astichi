"""Preliminary per-scope lowering implementation stubs."""

from astichi.assembler.scope_build import ScopeBuildSet
from astichi.assembler.scope_build import ScopeLowerer
from astichi.model import Composable


class PreliminaryScopeLowerer(ScopeLowerer):
    """Preliminary only: L1 builder lowering is still under design."""

    def lower_scope(self, build_set: ScopeBuildSet) -> Composable:
        raise NotImplementedError("preliminary assembler scope lowering")


__all__ = ["PreliminaryScopeLowerer"]

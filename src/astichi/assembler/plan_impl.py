"""Preliminary assembly-plan implementation stubs."""

from astichi.assembler.plan import AssemblyPlan
from astichi.assembler.plan import Contribution
from astichi.assembler.plan import ScopePlan
from astichi.model import Composable


class PreliminaryAssemblyPlan(AssemblyPlan):
    """Preliminary only: the concrete scope-tree plan is still under design."""

    def set_root(self, scope: ScopePlan) -> None:
        raise NotImplementedError("preliminary assembler plan")

    def add_child_scope(self, parent: ScopePlan, child: ScopePlan) -> None:
        raise NotImplementedError("preliminary assembler plan")

    def add_contribution(self, scope: ScopePlan, contribution: Contribution) -> None:
        raise NotImplementedError("preliminary assembler plan")

    def children_of(self, scope: ScopePlan) -> tuple[ScopePlan, ...]:
        raise NotImplementedError("preliminary assembler plan")

    def contributions_for_scope(
        self,
        scope: ScopePlan,
    ) -> tuple[Contribution, ...]:
        raise NotImplementedError("preliminary assembler plan")

    def instance_name_for(self, scope: ScopePlan, contribution: Contribution) -> str:
        raise NotImplementedError("preliminary assembler plan")

    def store_result(self, scope: ScopePlan, result: Composable) -> None:
        raise NotImplementedError("preliminary assembler plan")

    def result_for(self, scope: ScopePlan) -> Composable:
        raise NotImplementedError("preliminary assembler plan")


__all__ = ["PreliminaryAssemblyPlan"]

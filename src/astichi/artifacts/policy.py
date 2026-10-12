"""Owning structural-template policy, preserved with owned composables."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import TYPE_CHECKING

from astichi.artifacts.errors import CompiledTemplateBackendError

if TYPE_CHECKING:
    from astichi.artifacts.schema import CompiledTemplateInputs
    from astichi.model.basic import BasicComposable


@dataclass(frozen=True)
class StructuralTemplatePolicy:
    """P1 supports Python explicitly; native registration belongs to P2."""

    def check_backend(self) -> None:
        from astichi.lower_engine.native import select_lower_engine
        selected = select_lower_engine().selected_engine
        if selected != "python":
            raise CompiledTemplateBackendError(
                f"selected backend {selected} lacks native.compiled_template_artifact.v1; "
                "rebuild the compatible backend tuple or explicitly select python"
            )

    def __deepcopy__(self, memo: dict[int, object]) -> StructuralTemplatePolicy:
        return self


STRUCTURAL_POLICY = StructuralTemplatePolicy()


def merged_template_inputs(pieces: Iterable[BasicComposable]) -> CompiledTemplateInputs | None:
    """Propagate strict composition policy without retaining pieces or values."""
    from astichi.artifacts.schema import CompiledTemplateInputs
    from astichi.frontend.source_kind import ASTICHI_EMITTED_SOURCE
    selected = None
    external_specializations: set[str] = set()
    for piece in pieces:
        external_specializations.update(piece.bound_externals)
        inputs = piece._template_inputs
        if inputs is not None:
            external_specializations.update(inputs.external_specializations)
        if inputs is not None and inputs.policy is not None:
            inputs.check_backend()
            selected = inputs.policy
    if selected is None and not external_specializations:
        return None
    return CompiledTemplateInputs(ASTICHI_EMITTED_SOURCE, None, selected,
                                  frozenset(external_specializations))

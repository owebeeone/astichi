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
    """Require real structural ABI support after effective backend selection."""

    def check_backend(self) -> None:
        from astichi.lower_engine.native import select_lower_engine
        selected = select_lower_engine().selected_engine
        if selected == "python":
            return
        from astichi.lower_engine.native import native_capabilities
        capabilities = native_capabilities() or {}
        if ("native.compiled_template_artifact.v1" not in capabilities.get("engine_features", ())
                or type(capabilities.get("structural_payload_abi")) is not int
                or capabilities["structural_payload_abi"] != 1):
            raise CompiledTemplateBackendError(
                f"selected backend {selected} lacks compatible native.compiled_template_artifact.v1/ABI 1; "
                "rebuild the compatible backend tuple or explicitly select python")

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

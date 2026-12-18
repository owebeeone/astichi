"""Corrupt one evidence link at a time. The comparison must notice each (C3, C4)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace

import pytest

from astichi.observation import Composition
from tests.reference import cases
from tests.reference.evaluate import evaluate
from tests.reference.observe import Observed, differences, observe

# One reader whose route has two owners: the inner declines, the outer applies.
DECLINED = "nested reuse, B replaced"
# One reader whose route has two owners that both apply.
APPLIED = "swap twice, one build"


def _reader(layout: Composition, change: Callable[[tuple], tuple]) -> Composition:
    """Rewrite the forwarding record of the one reader that has one."""
    (index,) = [i for i, entry in enumerate(layout.inputs) if entry.forwarding]
    entry = layout.inputs[index]
    changed = replace(entry, forwarding=change(entry.forwarding))
    return replace(layout, inputs=(*layout.inputs[:index], changed, *layout.inputs[index + 1:]))


CORRUPTIONS: dict[str, tuple[str, Callable[[Composition], Composition]]] = {
    "a step is deleted": (DECLINED, lambda layout: _reader(layout, lambda steps: steps[1:])),
    "the applied step is deleted": (DECLINED, lambda layout: _reader(layout, lambda steps: steps[:1])),
    "a step is duplicated": (DECLINED, lambda layout: _reader(layout, lambda steps: (*steps, steps[-1]))),
    "the steps are reordered": (APPLIED, lambda layout: _reader(layout, lambda steps: steps[::-1])),
    "a declined step is reported as applied": (DECLINED, lambda layout: _reader(
        layout, lambda steps: (replace(steps[0], applied=True), *steps[1:]))),
    "a step names the wrong owner": (APPLIED, lambda layout: _reader(
        layout, lambda steps: (replace(steps[0], owner=steps[1].owner), steps[1]))),
    "a replaced default is reported as selected": (DECLINED, lambda layout: replace(
        layout, fallbacks=tuple(replace(g, selected=True) for g in layout.fallbacks))),
    "a default is left out": (DECLINED, lambda layout: replace(layout, fallbacks=layout.fallbacks[1:])),
    "a supply site is left out": (DECLINED, lambda layout: replace(layout, supplies=layout.supplies[1:])),
    "a supply site is invented": (DECLINED, lambda layout: replace(
        layout, supplies=(*layout.supplies, layout.supplies[0]))),
}


@pytest.mark.parametrize("name", [DECLINED, APPLIED])
def test_untouched_evidence_is_accepted(name: str) -> None:
    case = cases.named(name)
    assert differences(evaluate(case.assembly), observe(case.assembly), case.assembly) == []


@pytest.mark.parametrize("corruption", list(CORRUPTIONS))
def test_corrupted_evidence_is_noticed(corruption: str) -> None:
    name, corrupt = CORRUPTIONS[corruption]
    case = cases.named(name)
    seen = observe(case.assembly)
    forged = Observed(seen.tree, corrupt(seen.layout))
    assert forged.layout != seen.layout
    assert differences(evaluate(case.assembly), forged, case.assembly) != []

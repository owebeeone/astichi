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
# One edge into two targets: two uses of one instance, each with its own reader.
TWICE = "two targets, flag true"

type Forgery = Callable[[Composition], Composition]


def _reader(layout: Composition, change: Callable[[tuple], tuple]) -> Composition:
    """Rewrite the forwarding record of the one reader that has one."""
    (index,) = [i for i, entry in enumerate(layout.inputs) if entry.forwarding]
    entry = layout.inputs[index]
    changed = replace(entry, forwarding=change(entry.forwarding))
    return replace(layout, inputs=(*layout.inputs[:index], changed, *layout.inputs[index + 1:]))


def _owners_outward(layout: Composition) -> Composition:
    """Every step names the owner one level further out."""
    return _reader(layout, lambda steps: tuple(replace(s, owner=s.owner[:-1]) for s in steps))


def _swap_selection(layout: Composition) -> Composition:
    first, second = layout.fallbacks
    return replace(layout, fallbacks=(
        replace(first, selected=second.selected), replace(second, selected=first.selected)))


def _other_use(layout: Composition) -> Composition:
    """Every default is attributed to the root and to another hole name."""
    root = min((g.insertion for g in layout.fallbacks), key=len)[:1]
    return replace(layout, fallbacks=tuple(
        replace(g, insertion=root, name="other") for g in layout.fallbacks))


def _supplies_moved(layout: Composition) -> Composition:
    """Every supply site is given to the root."""
    return replace(layout, supplies=tuple(
        replace(site, owner=site.owner[:1], insertion=site.insertion[:1]) for site in layout.supplies))


def _one_supply_copied(layout: Composition) -> Composition:
    return replace(layout, supplies=(layout.supplies[0], *layout.supplies[:-1]))


def _route_moved(layout: Composition) -> Composition:
    """The route sits on an input of another use."""
    (index,) = [i for i, entry in enumerate(layout.inputs) if entry.forwarding]
    other = next(
        i for i, entry in enumerate(layout.inputs)
        if i != index and entry.insertion != layout.inputs[index].insertion
    )
    inputs = list(layout.inputs)
    inputs[other] = replace(inputs[other], forwarding=inputs[index].forwarding)
    inputs[index] = replace(inputs[index], forwarding=())
    return replace(layout, inputs=tuple(inputs))


def _stale_reader(layout: Composition) -> Composition:
    """The reader is reported one level deeper than it is."""
    (index,) = [i for i, entry in enumerate(layout.inputs) if entry.forwarding]
    entry = layout.inputs[index]
    stale = replace(entry, insertion=(*entry.insertion, entry.insertion[-1]))
    return replace(layout, inputs=(*layout.inputs[:index], stale, *layout.inputs[index + 1:]))


def _both_readers_one_use(layout: Composition) -> Composition:
    """Two uses of one instance are reported as one."""
    entries = [entry for entry in layout.inputs if entry.forwarding]
    first, second = entries
    merged = replace(second, insertion=first.insertion, forwarding=first.forwarding)
    return replace(layout, inputs=tuple(merged if e is second else e for e in layout.inputs))


def _defaults_on_one_use(layout: Composition) -> Composition:
    """Both defaults are attributed to one of two uses of one instance."""
    first, second = layout.fallbacks
    return replace(layout, fallbacks=(first, replace(second, insertion=first.insertion)))


def _supplies_on_one_use(layout: Composition) -> Composition:
    """Both supply sites are attributed to one of two uses of one instance."""
    first, second = layout.supplies
    return replace(layout, supplies=(
        first, replace(second, owner=first.owner, insertion=first.insertion)))


CORRUPTIONS: dict[str, tuple[str, Forgery]] = {
    "a step is deleted": (DECLINED, lambda layout: _reader(layout, lambda steps: steps[1:])),
    "the applied step is deleted": (DECLINED, lambda layout: _reader(layout, lambda steps: steps[:1])),
    "a step is duplicated": (DECLINED, lambda layout: _reader(layout, lambda steps: (*steps, steps[-1]))),
    "the steps are reordered": (APPLIED, lambda layout: _reader(layout, lambda steps: steps[::-1])),
    "a declined step is reported as applied": (DECLINED, lambda layout: _reader(
        layout, lambda steps: (replace(steps[0], applied=True), *steps[1:]))),
    "a step names the wrong owner": (APPLIED, lambda layout: _reader(
        layout, lambda steps: (replace(steps[0], owner=steps[1].owner), steps[1]))),
    "every step names the owner one level out": (DECLINED, _owners_outward),
    "the route sits on another use": (DECLINED, _route_moved),
    "the reader's path is stale": (APPLIED, _stale_reader),
    "two uses of one instance are reported as one": (TWICE, _both_readers_one_use),
    "a replaced default is reported as selected": (DECLINED, lambda layout: replace(
        layout, fallbacks=tuple(replace(g, selected=True) for g in layout.fallbacks))),
    "the selection is swapped between two defaults": (DECLINED, _swap_selection),
    "every default is attributed to another use and name": (DECLINED, _other_use),
    "a default is left out": (DECLINED, lambda layout: replace(layout, fallbacks=layout.fallbacks[1:])),
    "a supply site is left out": (DECLINED, lambda layout: replace(layout, supplies=layout.supplies[1:])),
    "a supply site is invented": (DECLINED, lambda layout: replace(
        layout, supplies=(*layout.supplies, layout.supplies[0]))),
    "one supply site is a copy of another": (DECLINED, _one_supply_copied),
    "every supply site is given another owner": (DECLINED, _supplies_moved),
    "two uses of one instance, both defaults on one": (TWICE, _defaults_on_one_use),
    "two uses of one instance, both supply sites on one": (TWICE, _supplies_on_one_use),
}


@pytest.mark.parametrize("name", [DECLINED, APPLIED, TWICE])
def test_untouched_evidence_is_accepted(name: str) -> None:
    case = cases.named(name)
    assert differences(evaluate(case.assembly), observe(case.assembly)) == []


@pytest.mark.parametrize("corruption", list(CORRUPTIONS))
def test_corrupted_evidence_is_noticed(corruption: str) -> None:
    name, corrupt = CORRUPTIONS[corruption]
    case = cases.named(name)
    seen = observe(case.assembly)
    forged = Observed(seen.tree, corrupt(seen.layout))
    assert forged.layout != seen.layout
    assert differences(evaluate(case.assembly), forged) != []


def test_what_the_comparison_does_not_see() -> None:
    # Stated in C3: operation numbers are not compared. This pins the limit,
    # so that closing it later shows up here.
    case = cases.named(DECLINED)
    seen = observe(case.assembly)
    renumbered = _reader(seen.layout, lambda steps: tuple(
        replace(s, origin=replace(s.origin, operation=s.origin.operation + 100)) for s in steps))
    assert renumbered != seen.layout
    assert differences(evaluate(case.assembly), Observed(seen.tree, renumbered)) == []

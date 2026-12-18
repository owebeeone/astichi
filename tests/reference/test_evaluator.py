"""The evaluator against the witness table, with expectations written by hand.

Every expected value here was derived from the rules in Astichi Lean
`dev-docs/ReferenceRules.md`. Nothing in this file imports Astichi.
"""

from __future__ import annotations

import pytest

from tests.reference import cases
from tests.reference.evaluate import RefusedAtBind, Returned, UnboundLocal, evaluate


@pytest.fixture(autouse=True)
def _astichi_lower_engine_matrix() -> None:
    """The evaluator has no engine, so it runs once."""


def steps(result, reader: tuple[str, ...]) -> list[tuple[tuple[str, ...], bool]]:
    return [
        [(step.owner.names, step.applied) for step in route.steps]
        for route in result.routes if route.reader.names == reader and route.steps
    ]


@pytest.mark.parametrize("case", cases.ALL, ids=lambda case: case.name)
def test_witness_outcome(case: cases.Case) -> None:
    assert evaluate(case.assembly).outcome == case.expected


def test_discarded_default_declines_and_stops_at_the_parameter() -> None:
    result = evaluate(cases.named("discarded default").assembly)
    assert steps(result, ("Host", "Reader")) == [[(("Host",), False)]]


def test_nested_reuse_declines_inner_and_applies_outer() -> None:
    result = evaluate(cases.named("nested reuse, B replaced").assembly)
    assert steps(result, ("Top", "A", "B", "Reader")) == [
        [(("Top", "A", "B"), False), (("Top", "A"), True)]
    ]
    both = evaluate(cases.named("nested reuse, both replaced").assembly)
    assert steps(both, ("Top", "A", "B", "Reader")) == [
        [(("Top", "A", "B"), False), (("Top", "A"), False)]
    ]


@pytest.mark.parametrize("name", [
    "nested reuse, saved before the reader", "nested reuse, saved after the reader",
])
def test_a_save_changes_neither_outcome_nor_route(name: str) -> None:
    # C2 and S7. The saved root is the same owner as what it wraps (F4).
    direct = evaluate(cases.named("nested reuse, B replaced").assembly)
    saved = evaluate(cases.named(name).assembly)
    assert saved.outcome == direct.outcome
    flags = lambda result: [[s.applied for s in r.steps] for r in result.routes if r.steps]  # noqa: E731
    assert flags(saved) == flags(direct)


def test_swap_twice_applies_once_per_use() -> None:
    result = evaluate(cases.named("swap twice, one build").assembly)
    assert steps(result, ("Root", "A", "B", "Leaf")) == [
        [(("Root", "A", "B"), True), (("Root", "A"), True)]
    ]
    retained = evaluate(cases.named("single swap behind two wrappers").assembly)
    assert [len(route.steps) for route in retained.routes if route.steps] == [1]


def test_one_edge_into_two_targets_is_two_uses() -> None:
    result = evaluate(cases.named("two targets, flag true").assembly)
    layers = [use for use in result.uses if use.name == "Layer"]
    readers = [route for route in result.routes if route.reader.name == "Read"]
    assert len(set(layers)) == 2 and len({route.reader for route in readers}) == 2
    # Each reader goes through its own use of the layer.
    owners = [step.owner for route in readers for step in route.steps]
    assert set(owners) == set(layers) and len(owners) == 2
    assert all(step.applied for route in readers for step in route.steps)
    assert len(result.selected) == 2  # each layer use keeps its own default


def test_nested_default_is_discarded_with_its_owner() -> None:
    assert evaluate(cases.named("nested default, outer replaced").assembly).selected == ()
    kept = evaluate(cases.named("nested default, untouched").assembly)
    assert [(use.names, hole) for use, hole in kept.selected] == [(("P",), "a"), (("P",), "b")]


def test_supply_sites_are_declarations_only() -> None:
    result = evaluate(cases.named("supply sites").assembly)
    assert result.outcome == Returned(22)
    assert steps(result, ("Host", "Reader")) == [[(("Host",), True)]]


def test_refusals_are_distinct_outcomes() -> None:
    assert evaluate(cases.named("second redirect, direct").assembly).outcome == RefusedAtBind()
    assert evaluate(cases.named("bind selecting nothing").assembly).outcome == RefusedAtBind()
    assert RefusedAtBind() != UnboundLocal()

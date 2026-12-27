"""Bounded families: the evaluator against arithmetic, and Astichi against the evaluator.

``ASTICHI_REFERENCE_FULL`` is off by default: every seventh chain (182
of 1,269) is then compared with Astichi. Set it to ``1`` to compare
every chain, which takes about a minute for the whole package.
"""

from __future__ import annotations

import os

import pytest

from tests.reference import cases, families
from tests.reference.evaluate import evaluate
from tests.reference.model import Assembly, Const, Hole, Import, Pass, Piece, Read, Return, Write
from tests.reference.outcomes import (
    Invalid,
    RefusedAtBuild,
    Returned,
    UnfilledHole,
    UnresolvedDemand,
    Unexpected,
)
from tests.reference.recorded import WRITERS
from tests.reference.survey import Difference, Report, compare, reduce, survey

FULL = os.environ.get("ASTICHI_REFERENCE_FULL", "0") == "1"
CHAINS = list(families.chains())


def engine_free(request: pytest.FixtureRequest) -> None:
    if "native" in request.node.name:
        pytest.skip("no engine is involved")


def all_agreed(report: Report, generated: int) -> None:
    """Every generated assembly was compared and agreed. None was set aside."""
    assert report.generated == generated
    assert report.outside == 0 and report.invalid == []
    assert [d.name for d in report.differences] == []
    assert sum(report.agreed.values()) == generated


def test_evaluator_agrees_with_arithmetic_on_every_chain(request: pytest.FixtureRequest) -> None:
    # Two derivations of Family A that share no code: the walk through owners,
    # and plain composition of the maps from the inside out.
    engine_free(request)
    for name, assembly, words in CHAINS:
        assert evaluate(assembly).outcome == Returned(families.composed(words)), name


def test_evaluator_gives_nested_defaults_their_value_by_hand(request: pytest.FixtureRequest) -> None:
    # Family C by a second derivation. Each layer renames cost to price while its
    # default is kept. The reader gets the parameter only if every default is replaced.
    engine_free(request)
    expected = {True: Returned(7), False: Returned(41)}
    seen = {True: 0, False: 0}
    for name, assembly in families.defaults():
        every_default_replaced = set(name.split()[1]) == {"r"}
        assert evaluate(assembly).outcome == expected[every_default_replaced], name
        seen[every_default_replaced] += 1
    assert seen == {True: 10, False: 42}


def test_astichi_agrees_on_chains() -> None:
    chosen = CHAINS if FULL else CHAINS[::7]
    all_agreed(survey((name, assembly) for name, assembly, _ in chosen), len(chosen))


def test_astichi_agrees_on_nested_defaults() -> None:
    all_agreed(survey(families.defaults()), 52)


def test_a_family_that_compares_nothing_does_not_pass(monkeypatch: pytest.MonkeyPatch) -> None:
    # If the evaluator set every case aside as the author's mistake, nothing
    # would be compared. That must not look like agreement.
    from tests.reference import evaluate as module, survey as surveying

    def nothing(assembly):
        return module.Result(Invalid())

    monkeypatch.setattr(surveying, "evaluate", nothing)
    with pytest.raises(AssertionError):
        all_agreed(survey(families.defaults()), 52)


def test_astichi_differs_on_writers_only_as_recorded() -> None:
    # Each recorded difference is held to both outcomes: what the rules give
    # and what Astichi did when it was recorded (findings 1 and 2).
    report = survey(families.writers())
    assert report.outside == 0 and report.generated == 192
    seen = {
        d.name.removeprefix("writer "): (d.expected, d.actual)
        for d in (*report.differences, *report.invalid)
    }
    assert {n: o for n, o in seen.items() if WRITERS.get(n) != o} == {}, "new or changed"
    assert sorted(set(WRITERS) - set(seen)) == [], "a recorded difference no longer occurs"
    # Every count follows from `recorded.py`, so removing a row there is enough.
    invalid = [name for name, (expected, _) in WRITERS.items() if isinstance(expected, Invalid)]
    assert sum(report.agreed.values()) == 192 - len(WRITERS)
    assert len(report.invalid) == len(invalid)
    assert len(report.differences) == len(WRITERS) - len(invalid)
    # The rules call exactly these invalid, and each is the import behind a
    # wrapper that did not ask, with a name of the function's own in play.
    assert all(isinstance(d.expected, Invalid) for d in report.invalid)
    assert all(d.name.endswith("wrapped") and "/plain/" not in "/" + d.name.split(" ", 1)[1]
               for d in report.invalid)


def test_reducer_shrinks_a_difference_and_keeps_both_outcomes() -> None:
    name = "writer plain/private/outer pass/two holes/writer first/wrapped"
    (assembly,) = [a for n, a in families.writers() if n == name]
    found = compare(name, assembly)
    assert isinstance(found, Difference)
    smallest = reduce(found)
    assert smallest.kind == found.kind == (Returned(23), Returned(5))
    # What is left is the writer, the reader and the function they sit in.
    assert len(smallest.assembly.actions) == 5 < len(assembly.actions)


def test_reducer_does_not_drift_to_another_defect() -> None:
    # A private write captures an outer-bound read (finding 1). Removing the
    # writer and the reader would leave the outer import beside a local
    # (finding 5), which has other values. The reduction must not go there.
    outer = Piece((Import("x"), Hole("f"))).bind(x="renamed")
    function = cases.fn(Import("x", outer=True), Hole("a"), Write("renamed", Const(5)),
                        Return(Read("x")))
    capture = cases.assembly(
        {"R": Piece((Return(Pass("z", outer=True)),)), "W": Piece((Write("z", Const(6)),)),
         "Outer": outer, "Fn": function},
        cases.add("Outer", "f", "Fn"), cases.add("Fn", "a", "W", 0), cases.add("Fn", "a", "R", 1))
    found = compare("capture", capture)
    assert isinstance(found, Difference) and found.kind == (Returned(33), Returned(6))
    smallest = reduce(found)
    assert smallest.kind == found.kind
    # The writer and the reader that make the capture are both still there.
    registered = {a.name: a.piece for a in smallest.assembly.actions if hasattr(a, "piece")}
    assert registered["W"].items == (Write("z", Const(6)),)
    assert registered["R"].items == (Return(Pass("z", outer=True)),)
    # What the capture does not need is gone: the function's own local and return.
    assert registered["Fn"].items != function.items


def test_reducer_keeps_the_reason_of_a_refusal(monkeypatch: pytest.MonkeyPatch) -> None:
    from tests.reference import survey as surveying

    original = cases.assembly({"Host": cases.fn(Hole("b"), Return(Pass("x")))})
    smaller = cases.assembly({"Host": cases.fn(Return(Pass("x")))})
    found = Difference("unfilled", original, RefusedAtBuild(UnfilledHole()), Returned(22))
    smaller_description = surveying.describe(smaller)
    compared: list[list[str]] = []

    def compare_candidates(name: str, candidate: Assembly) -> Difference | None:
        description = surveying.describe(candidate)
        compared.append(description)
        if description == smaller_description:
            return Difference(name, candidate, RefusedAtBuild(UnresolvedDemand()), Returned(22))
        return None

    monkeypatch.setattr(surveying, "compare", compare_candidates)
    assert reduce(found) == found
    assert smaller_description in compared


def test_recorded_writer_outcomes_are_of_the_kinds_the_findings_give() -> None:
    # The numbers that findings 1 and 2 state. Change them here and there together.
    kinds = lambda rows: sorted(type(a).__name__ for _, a in rows)  # noqa: E731
    finding_1 = [pair for pair in WRITERS.values() if pair[0] == Returned(23)]
    finding_2 = [pair for pair in WRITERS.values() if isinstance(pair[0], Invalid)]
    assert len(finding_1) == 12 and len(finding_2) == 48
    assert kinds(finding_1) == ["Returned"] * 4 + ["UnboundLocal"] * 4 + ["Unexpected"] * 4
    assert kinds(finding_2) == ["Returned"] * 24 + ["UnboundLocal"] * 8 + ["Unexpected"] * 16
    assert all(a.kind is NameError for _, a in WRITERS.values() if isinstance(a, Unexpected))

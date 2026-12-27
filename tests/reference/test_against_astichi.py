"""Astichi against the rules, case by case, on both engines."""

from __future__ import annotations

import ast

import pytest

from astichi.cache import GeneratedAstCache
from tests.reference import cases
from tests.reference.evaluate import evaluate
from tests.reference.model import Add
from tests.reference.observe import differences, observe
from tests.reference.outcomes import (
    NoSuchHole,
    NoSuchUse,
    Outcome,
    RefusedAtBuild,
    Returned,
    UnboundLocal,
    Unexpected,
)
from tests.reference.render import Rendering, run
from tests.reference.survey import compare, describe


def account(case: cases.Case, actual: Outcome | Unexpected) -> str:
    lines = [f"{case.name}: the rules give {case.expected}, Astichi gives {actual}"]
    if case.open:
        lines.append(f"recorded as finding {case.finding}, where Astichi gave {case.astichi}")
    return "\n".join([*lines, *describe(case.assembly)])


def check(case: cases.Case, actual: Outcome | Unexpected) -> None:
    if not case.open:
        assert actual == case.expected, account(case, actual)
        return
    # A known difference, held to exactly what Astichi did when it was recorded.
    assert actual != case.expected, (
        "Astichi now agrees with the rules. Remove astichi= and finding= from this "
        "case and update the finding.\n" + account(case, actual)
    )
    assert actual == case.astichi, (
        "Astichi still differs from the rules, in a new way.\n" + account(case, actual)
    )


@pytest.mark.parametrize("case", cases.ALL, ids=lambda case: case.name)
def test_outcome_matches_the_rules(case: cases.Case) -> None:
    check(case, run(case.assembly))


def _observable(case: cases.Case) -> bool:
    return not case.open and isinstance(case.expected, (Returned, UnboundLocal))


@pytest.mark.parametrize("case", [c for c in cases.ALL if _observable(c)], ids=lambda c: c.name)
def test_observation_matches_the_rules(case: cases.Case) -> None:
    if case.unobserved:
        # A known gap: the observer has no step for this derivation and says so.
        with pytest.raises(ValueError, match="unexpected identifier substitution"):
            observe(case.assembly)
        return
    seen = observe(case.assembly)
    ordinary = Rendering(case.assembly).built().to_executable_ast()
    assert ast.dump(seen.tree) == ast.dump(ordinary)
    assert differences(evaluate(case.assembly), seen) == [], account(case, case.expected)


@pytest.mark.parametrize("backwards", [False, True])
def test_one_cache_serves_every_case_in_either_order(tmp_path, backwards: bool) -> None:
    # Two assemblies with one cache key must have one meaning.
    cache = GeneratedAstCache(tmp_path)
    for case in reversed(cases.ALL) if backwards else cases.ALL:
        check(case, run(case.assembly, cache=cache))
    for case in cases.ALL:
        check(case, run(case.assembly, cache=cache))


@pytest.mark.parametrize("name", list(cases.NOT_MODELLED))
def test_nothing_is_compared_where_the_evaluator_declines(name: str) -> None:
    assert compare(name, cases.NOT_MODELLED[name]) is None


class _Spy:
    """Stands in for a builder and records the attribute path of each call."""

    def __init__(self, calls: list, path: tuple[str, ...] = ()) -> None:
        self._calls = calls
        self._path = path

    def __getattr__(self, name: str) -> _Spy:
        return _Spy(self._calls, (*self._path, name))

    def __call__(self, **options: object) -> None:
        self._calls.append((self._path, options))


def test_the_renderer_sends_every_address_and_request_as_written() -> None:
    # The renderer must not choose what is compared. Each edge reaches Astichi
    # with the target, hole, source, order and request of the model, unchanged.
    edges = [
        action for case in cases.ALL for action in case.assembly.actions
        if isinstance(action, Add)
    ]
    assert any(len(edge.target) > 2 for edge in edges) and any(edge.request for edge in edges)
    for edge in edges:
        calls: list = []
        Rendering.add(_Spy(calls), edge)
        options = {"order": edge.order, **({"arg_names": dict(edge.request)} if edge.request else {})}
        assert calls == [((*edge.target, edge.hole, "add", edge.source), options)]


def test_a_wrong_engine_name_is_raised_not_compared(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ASTICHI_LOWER_ENGINE", "bogus")
    with pytest.raises(ValueError, match="unknown lower engine"):
        run(cases.named("discarded default").assembly)


def test_a_refusal_for_another_reason_is_a_difference() -> None:
    # The rules refuse this for its unfilled hole. Astichi refuses it for an
    # address it cannot follow (finding 4). The two refusals are not the same.
    masked = cases.assembly(
        {"Root": cases.fn(cases.Hole("top"), cases.Hole("other")),
         "A": cases.Piece((cases.Import("x"), cases.Import("y"), cases.Hole("a"))).bind(x="y", y="x")},
        cases.add("Root", "top", "A"), cases.Save("Mid"), cases.Save("Final"),
        cases.Register("Leaf", cases.OUTER_X), cases.add("Final.Mid.Root.A", "a", "Leaf"))
    found = compare("masked", masked)
    assert not isinstance(found, Outcome.__value__) and found is not None
    assert type(found.expected) is type(found.actual)
    assert found.expected.reason != found.actual.reason


def test_an_address_astichi_cannot_follow_is_not_a_missing_hole() -> None:
    # The author's fault here is a hole that is not there. Astichi refuses the
    # address first, which is finding 4. Both concern a target, and they differ.
    masked = cases.assembly(
        {"Root": cases.fn(cases.Hole("top")),
         "A": cases.Piece((cases.Import("x"), cases.Import("y"), cases.Hole("a"))).bind(x="y", y="x"),
         "Fill": cases.OUTER_X},
        cases.add("Root", "top", "A"), cases.add("A", "a", "Fill"),
        cases.Save("Mid"), cases.Save("Final"),
        cases.Register("Leaf", cases.EMPTY), cases.add("Final.Mid.Root.A", "nowhere", "Leaf"))
    found = compare("masked", masked)
    assert not isinstance(found, Outcome.__value__) and found is not None
    assert (found.expected, found.actual) == (
        RefusedAtBuild(NoSuchHole()), RefusedAtBuild(NoSuchUse()))

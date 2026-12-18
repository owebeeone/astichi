"""Bounded families: the evaluator against arithmetic, and Astichi against the evaluator."""

from __future__ import annotations

import os

import pytest

from tests.reference import families
from tests.reference.evaluate import Returned, evaluate
from tests.reference.survey import Difference, compare, reduce, survey

FULL = os.environ.get("ASTICHI_REFERENCE_FULL", "") not in ("", "0")
CHAINS = list(families.chains())


def test_evaluator_agrees_with_arithmetic_on_every_chain(request: pytest.FixtureRequest) -> None:
    # Two derivations of Family A that share no code: the walk through owners,
    # and plain composition of the maps from the inside out.
    if "native" in request.node.name:
        pytest.skip("no engine is involved")
    for name, assembly, words in CHAINS:
        assert evaluate(assembly).outcome == Returned(families.composed(words)), name


def test_astichi_agrees_on_chains() -> None:
    # Every chain with ASTICHI_REFERENCE_FULL=1, otherwise every seventh.
    chosen = CHAINS if FULL else CHAINS[::7]
    report = survey((name, assembly) for name, assembly, _ in chosen)
    assert report.outside == 0
    assert [d.name for d in report.differences] == []


def test_astichi_agrees_on_nested_defaults() -> None:
    report = survey(families.defaults())
    assert report.outside == 0 and report.generated == 52
    assert [d.name for d in report.differences] == []


def _captured(name: str) -> bool:
    """A private write captures an outer-bound read of the same spelling.

    Finding 1 in Astichi Lean `dev-docs/ReferenceFindings.md`.
    """
    host, writer, reader, _layout, rest = name.removeprefix("writer ").split("/", 4)
    if host != "plain" or writer != "private" or not reader.startswith("outer"):
        return False
    return not (reader.endswith("import") and rest.startswith("reader first"))


def test_astichi_differs_on_writers_only_where_recorded() -> None:
    report = survey(families.writers())
    assert report.outside == 0 and report.generated == 192
    differing = {d.name for d in report.differences}
    expected = {name for name, _ in families.writers() if _captured(name)}
    assert differing - expected == set(), "a new difference"
    assert expected - differing == set(), "a recorded difference no longer occurs"
    # An import behind a piece that did not ask for the name is the author's
    # mistake. Every such case has the wrapper and a name of the function's own.
    assert len(report.invalid) == 48
    assert all(d.name.endswith("wrapped") and "/plain/" not in "/" + d.name.split(" ", 1)[1]
               for d in report.invalid)


def test_reducer_shrinks_a_difference_and_keeps_its_kind() -> None:
    name = "writer plain/private/outer pass/two holes/writer first/wrapped"
    (assembly,) = [a for n, a in families.writers() if n == name]
    found = compare(name, assembly)
    assert isinstance(found, Difference)
    smallest = reduce(found)
    assert smallest.kind == found.kind
    assert len(smallest.assembly.actions) < len(assembly.actions)
    # What is left is the writer, the reader and the function they sit in.
    assert len(smallest.assembly.actions) == 5

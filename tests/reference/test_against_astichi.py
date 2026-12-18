"""Astichi against the rules, case by case, on both engines."""

from __future__ import annotations

import ast

import pytest

from astichi.cache import GeneratedAstCache
from tests.reference import cases
from tests.reference.evaluate import Returned, UnboundLocal, evaluate
from tests.reference.observe import differences, observe
from tests.reference.render import Rendering, run

CASES = [
    pytest.param(
        case, id=case.name,
        marks=[pytest.mark.xfail(strict=True, reason="known difference, see ReferenceWitnesses")]
        if case.open else [],
    )
    for case in cases.ALL
]


@pytest.mark.parametrize("case", CASES)
def test_outcome_matches_the_rules(case: cases.Case) -> None:
    assert run(case.assembly) == case.expected


def _observable(case: cases.Case) -> bool:
    return not case.open and isinstance(case.expected, (Returned, UnboundLocal))


@pytest.mark.parametrize("case", [c for c in cases.ALL if _observable(c)], ids=lambda c: c.name)
def test_observation_matches_the_rules(case: cases.Case) -> None:
    if case.unobserved:
        # A known gap: the observer has no step for this derivation and says so.
        with pytest.raises(ValueError):
            observe(case.assembly)
        return
    seen = observe(case.assembly)
    ordinary = Rendering(case.assembly).builder().build().to_executable_ast()
    assert ast.dump(seen.tree) == ast.dump(ordinary)
    assert differences(evaluate(case.assembly), seen, case.assembly) == []


@pytest.mark.parametrize("backwards", [False, True])
def test_one_cache_serves_every_case_in_either_order(tmp_path, backwards: bool) -> None:
    # Two assemblies with one cache key must have one meaning.
    cache = GeneratedAstCache(tmp_path)
    order = [c for c in cases.ALL if not c.open]
    for case in reversed(order) if backwards else order:
        assert run(case.assembly, cache=cache) == case.expected, case.name
    for case in order:
        assert run(case.assembly, cache=cache) == case.expected, case.name

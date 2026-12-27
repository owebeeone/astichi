"""Change one decision of the evaluator at a time. A recorded case must notice.

`test_every_rule_clause_is_taken_by_a_recorded_case` shows that each
listed clause is reached. It does not show that reaching it decides
anything. Here each mutant is the evaluator's own source with one
decision changed, and at least one recorded expectation, or one
assembly the evaluator declines, must then come out differently.

Nothing in this file imports Astichi.
"""

from __future__ import annotations

import sys
import types
from pathlib import Path

import pytest

from tests.reference import cases
from tests.reference import evaluate as original

MUTANTS: dict[str, tuple[str, str]] = {
    "locals are keyed by the names on the way to a use": (
        '                return ("local", owner, symbol, owner.scope(scope))',
        '                return ("local", owner.path, symbol, owner.scope(scope))',
    ),
    "a write declares even inside a replaced default": (
        "            if any(owner.live(at) for at in writes):",
        "            if writes:",
    ),
    "a piece-level local is not seen from the piece's function": (
        "        for depth in range(len(place.functions), -1, -1):",
        "        for depth in (len(place.functions),):",
    ),
    "a write of a parameter's symbol makes a new local": (
        "            if function is not None and symbol in function.params:",
        "            if False:",
    ),
    "a request on an edge is not checked": (
        "                bound = facts.accept(\n"
        "                    facts.bound, request, RefusedAtBuild, self.fired, rules.Q4_EDGE\n"
        "                )",
        "                bound = {**facts.bound, **dict(request)}",
    ),
    "a request on an edge for a site inside a default suite is answered": (
        "            if any(place.defaults for key, _ in request for _, place in facts.sites.get(key, [])):",
        "            if False:",
    ),
    "a request with no live site still applies": (
        "                if any(owner.live(site) for _, site in owner.facts.sites.get(symbol, [])):",
        "                if True:",
    ),
    "an import takes a name through a piece that did not ask": (
        "            if binding is not None and (asked or not imported):",
        "            if binding is not None:",
    ),
    "a pass does not take a name through a piece that did not ask": (
        "            if binding is not None and (asked or not imported):",
        "            if binding is not None and asked:",
    ),
    "the asking is not renewed by a request": (
        "                    asked, hidden = True, False\n",
        "                    hidden = False\n",
    ),
    "a name skipped before a request still counts": (
        "                    asked, hidden = True, False\n",
        "                    asked = True\n",
    ),
    "an import after a request nobody asked for is answered": (
        "                if imported and not settled:",
        "                if False:",
    ),
    "an untouched plain demand is accepted": (
        "        if not outer and not touched:",
        "        if False:",
    ),
    "a later request settles an earlier one that was not": (
        "                    settled = settled and asked and self.asks(owner, target)",
        "                    settled = asked and self.asks(owner, target)",
    ),
    "a pass is held to what an import may take": (
        "                if imported and not settled:",
        "                if not settled:",
    ),
    "what lies below a refused edge request is judged as well": (
        "            if use.refused:\n                return",
        "            if False:\n                return",
    ),
    "a refused edge request is forgotten across a save": (
        "(*prefix, *saved.path), saved=True, refused=saved.refused,",
        "(*prefix, *saved.path), saved=True,",
    ),
    "more than one faulty edge is answered": (
        "        if len(self.troubled) > 1:",
        "        if False:",
    ),
    "a faulty edge that carries a request is answered": (
        "            if self.edges[ordinal].request:",
        "            if False:",
    ),
    "an unfilled hole is accepted": (
        "                    if not children and item.default is None:",
        "                    if False:",
    ),
    "a replaced default still runs": (
        "                            return done\n                elif item.default is not None:",
        "                            return done\n                if item.default is not None:",
    ),
    "two kinds of fault are answered with the first": (
        "        if len(self.found) > 1:",
        "        if False:",
    ),
    "a site with no request reads past the piece's own name": (
        "        if own is None and self.find(use, place, key, note=False) is not None:",
        "        if False:",
    ),
    "a shared write does not make the name a local of the function": (
        "        self.makes_local = set(self.shared_writes(use, function.body, body))",
        "        self.makes_local = set()",
    ),
    "a saved root does not answer to its saved name": (
        "(use, whole[:length], rules.S3_SAVED_ROOT) for length in range(1, len(whole))",
        "(use, whole[:length], rules.S3_SAVED_ROOT) for length in ()",
    ),
    "a saved contribution does not come first on a tie": (
        "                    key = (added.order, self.generation, ordinal)",
        "                    key = (added.order, -self.generation, ordinal)",
    ),
}


def mutant(old: str, new: str) -> types.ModuleType:
    source = Path(original.__file__).read_text()
    assert source.count(old) == 1, "the mutated line is no longer in the evaluator"
    module = types.ModuleType("tests.reference._mutant")
    module.__package__ = "tests.reference"
    sys.modules[module.__name__] = module
    try:
        exec(compile(source.replace(old, new), "<mutant>", "exec"), module.__dict__)  # noqa: S102
    finally:
        del sys.modules[module.__name__]
    return module


def noticed(module: types.ModuleType) -> list[str]:
    """The recorded cases and declined assemblies that come out differently."""
    found: list[str] = []
    for case in cases.ALL:
        try:
            same = module.evaluate(case.assembly).outcome == case.expected
        except Exception:  # noqa: BLE001
            same = False
        if not same:
            found.append(case.name)
    for name, assembly in cases.NOT_MODELLED.items():
        try:
            module.evaluate(assembly)
        except module.OutsideScope:
            continue
        except Exception:  # noqa: BLE001
            pass
        found.append(f"declined: {name}")
    return found


@pytest.fixture(autouse=True)
def _astichi_lower_engine_matrix() -> None:
    """The evaluator has no engine, so this runs once."""


def test_the_unchanged_evaluator_is_not_noticed() -> None:
    same = mutant("def evaluate(assembly: Assembly) -> Result:", "def evaluate(assembly: Assembly) -> Result:")
    assert noticed(same) == []


@pytest.mark.parametrize("change", list(MUTANTS))
def test_a_changed_decision_is_noticed(change: str) -> None:
    assert noticed(mutant(*MUTANTS[change])) != [], change

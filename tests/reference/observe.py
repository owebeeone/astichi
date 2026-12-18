"""Compare Astichi's observation of a build with the evaluator's routes (C3, C4)."""

from __future__ import annotations

import ast
from dataclasses import dataclass

import astichi
from astichi.observation import Composition

from .evaluate import Result
from .model import Add, Assembly, Register
from .render import Rendering


class _Recorder:
    def __init__(self) -> None:
        self.layout: Composition | None = None

    def bind_identifiers(self, batch: object) -> None:
        pass

    def compose(self, composition: Composition) -> None:
        self.layout = composition

    def rename(self, decisions: object) -> None:
        pass

    def finish(self, executable: ast.Module) -> ast.Module:
        return executable


@dataclass(frozen=True)
class Observed:
    tree: ast.Module
    layout: Composition


def observe(assembly: Assembly) -> Observed:
    """Build the assembly under observation, from the first bind on."""
    recorder = _Recorder()
    with astichi.observe(recorder) as session:
        rendering = Rendering(assembly)
        for action in assembly.actions:
            if isinstance(action, Register):
                rendering.piece(action.piece)
        tree = session.finish(rendering.builder().build())
    assert recorder.layout is not None
    return Observed(tree, recorder.layout)


def differences(expected: Result, observed: Observed, assembly: Assembly) -> list[str]:
    """Every way the observation disagrees with the rules. Empty means none."""
    found: list[str] = []
    layout = observed.layout
    wanted = [route.steps for route in expected.routes if route.steps]
    actual = [entry.forwarding for entry in layout.inputs if entry.forwarding]
    if [[s.applied for s in route] for route in wanted] != [[f.applied for f in route] for route in actual]:
        found.append(
            f"routes: expected {[[s.applied for s in r] for r in wanted]}, "
            f"observed {[[f.applied for f in r] for r in actual]}"
        )
    else:
        # C3: owners match insertion paths one to one.
        forward: dict[object, object] = {}
        backward: dict[object, object] = {}
        for route, seen in zip(wanted, actual):
            for step, attempt in zip(route, seen):
                if forward.setdefault(step.owner, attempt.owner) != attempt.owner or (
                    backward.setdefault(attempt.owner, step.owner) != step.owner
                ):
                    found.append(f"owner {step.owner} is not one insertion: {attempt.owner}")
    # F4: innermost first. Each owner encloses the one before it and the reader.
    for entry in layout.inputs:
        inner = entry.insertion
        for attempt in entry.forwarding:
            if not (len(attempt.owner) < len(inner) and inner[: len(attempt.owner)] == attempt.owner):
                found.append(f"owner {attempt.owner} does not enclose {inner}")
            inner = attempt.owner
    selected = sum(1 for gate in layout.fallbacks if gate.selected)
    if (len(layout.fallbacks), selected) != (expected.defaults, len(expected.selected)):
        found.append(
            f"defaults: expected {len(expected.selected)} of {expected.defaults} selected, "
            f"observed {selected} of {len(layout.fallbacks)}"
        )
    edge_requests = any(isinstance(a, Add) and a.request for a in assembly.actions)
    if not edge_requests and len(layout.supplies) != expected.supplies:
        found.append(f"supply sites: expected {expected.supplies}, observed {len(layout.supplies)}")
    return found

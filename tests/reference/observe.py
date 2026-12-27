"""Compare Astichi's observation of a build with the evaluator's routes (C3, C4)."""

from __future__ import annotations

import ast
from collections import Counter
from dataclasses import dataclass

import astichi
from astichi.observation import Composition, InsertionPath

from .evaluate import Result, UseId
from .model import Assembly
from .render import Rendering, Stopped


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
        try:
            rendering.pieces()
            composed = rendering.built()
        except Stopped as stopped:
            raise stopped.error from stopped
        tree = session.finish(composed)
    assert recorder.layout is not None
    return Observed(tree, recorder.layout)


class _Pairing:
    """Uses of the rules against insertion paths of the observation, one to one."""

    def __init__(self, found: list[str]) -> None:
        self.found = found
        self.forward: dict[UseId, InsertionPath] = {}
        self.backward: dict[InsertionPath, UseId] = {}

    def match(self, use: UseId, path: InsertionPath) -> None:
        if self.forward.setdefault(use, path) != path or self.backward.setdefault(path, use) != use:
            self.found.append(f"use {use} is not one insertion: {path}")


def differences(expected: Result, observed: Observed) -> list[str]:
    """Where the observation departs from the rules. Empty means nowhere.

    Compared, by the instance names on the way to each use: which uses
    read through an owner and in what order, every owner on each route
    with its applied flag, and what each use holds: its defaults with
    their selections and its number of supply sites. Readers and owners
    must also pair with insertion paths one to one. That, and comparing
    holdings use by use, tells two uses of one instance apart.

    Not compared: the operation numbers, and which occurrence inside a
    use carries a route when that use has more than one.
    """
    found: list[str] = []
    layout = observed.layout
    sources = {insertion.serial: insertion.source for insertion in layout.insertions}

    def names(path: InsertionPath) -> tuple[str, ...]:
        return tuple(sources[serial] for serial in path)

    # C3: one record per reader, in tree order, with every owner by name.
    wanted = [
        (route.reader.names, [(step.owner.names, step.applied) for step in route.steps])
        for route in expected.routes if route.steps
    ]
    actual = [
        (names(entry.insertion), [(names(f.owner), f.applied) for f in entry.forwarding])
        for entry in layout.inputs if entry.forwarding
    ]
    if wanted != actual:
        found.append(f"routes: expected {wanted}, observed {actual}")
    else:
        pairing = _Pairing(found)
        routes = [route for route in expected.routes if route.steps]
        entries = [entry for entry in layout.inputs if entry.forwarding]
        for route, entry in zip(routes, entries):
            pairing.match(route.reader, entry.insertion)
            for step, attempt in zip(route.steps, entry.forwarding):
                pairing.match(step.owner, attempt.owner)
    # F4: innermost first. Each owner encloses the one before it and the reader.
    for entry in layout.inputs:
        inner = entry.insertion
        for attempt in entry.forwarding:
            if not (len(attempt.owner) < len(inner) and inner[: len(attempt.owner)] == attempt.owner):
                found.append(f"owner {attempt.owner} does not enclose {inner}")
            inner = attempt.owner
    # C4: what each use holds. Two uses of one instance are two uses here
    # as well: each must hold its own defaults and its own supply sites.
    held: dict[UseId, list[object]] = {use: [] for use in expected.uses}
    for use, hole, chosen in expected.defaults:
        held[use].append(("default", hole, chosen))
    for use, sites in expected.supplies:
        held[use].append(("supply sites", sites))
    seen: dict[InsertionPath, list[object]] = {}
    for gate in layout.fallbacks:
        seen.setdefault(gate.insertion, []).append(("default", gate.name, gate.selected))
    for owner, sites in Counter(site.owner for site in layout.supplies).items():
        seen.setdefault(owner, []).append(("supply sites", sites))

    def by_names(found: dict, name) -> list[tuple[tuple[str, ...], list[str]]]:
        return sorted((name(key), sorted(map(repr, records))) for key, records in found.items() if records)

    wanted_holdings = by_names(held, lambda use: use.names)
    if wanted_holdings != by_names(seen, names):
        found.append(
            f"defaults and supply sites: expected {wanted_holdings}, observed {by_names(seen, names)}"
        )
    return found

"""Isolated producer probe. Only the test imports Astichi's private capture APIs."""

from __future__ import annotations

import ast
from copy import deepcopy
from dataclasses import dataclass
from itertools import groupby
from typing import Protocol

from astichi.hygiene.api import ScopeAnalysis
from astichi.materialize import api
from astichi.materialize.bindings import BindingCapture, BlockInsertion
from astichi.model.basic import BasicComposable


@dataclass(frozen=True)
class Occurrence:
    index: int
    initial: str
    scope: int | None
    domain: int | None


class Observer(Protocol):
    def define(
        self, part: int, tree: ast.Module, names: dict[ast.Name, Occurrence]
    ) -> None: ...
    def insert(self, parent: int, hole: str, child: int) -> None: ...
    def resolve(self, decisions: dict[Occurrence, str]) -> None: ...


class Trace(BindingCapture):
    """Observe one selected function's ordered block insertions and lexical renames."""

    def __init__(self, function: str, observer: Observer) -> None:
        super().__init__()
        self.function = function
        self.observer = observer
        self.pending: dict[Occurrence, ast.Name] = {}
        self.parts = 0

    def observe(self, tree: ast.Module, analysis: ScopeAnalysis) -> None:
        super().observe(tree, analysis)
        # Work on a private copy. Astichi clones marker arguments when it
        # strips a pass, so keep an opaque occurrence number across that clone.
        memo: dict[int, object] = {}
        copy = deepcopy(tree, memo)
        self.originals: list[ast.Name] = []
        routes = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.Name):
                setattr(memo[id(node)], "_observer_number", len(self.originals))
                self.originals.append(node)
            if isinstance(node, ast.stmt):
                routes[memo[id(node)]] = self._blocks[node]
        # Reuse the producer's own ordering and stripping on the unrenamed
        # input. No lexical decision comes from the finished executable.
        api._realize_insertions(copy)
        api._strip_residual_markers(copy, comment_policy=api._EXECUTABLE_COMMENT_POLICY)
        api._strip_keep_identifier_suffix(copy)
        matches = [
            f
            for f in copy.body
            if isinstance(f, ast.FunctionDef) and f.name == self.function
        ]
        if len(matches) != 1:
            raise ValueError("select exactly one function")
        fn = matches[0]
        if any(isinstance(n, ast.arg) for n in ast.walk(fn.args)):
            raise ValueError("pilot requires a zero-argument function")
        self.routes: dict[ast.stmt, tuple[BlockInsertion, ...]] = routes
        self._suite(fn.body, routes[fn])

    def _suite(
        self, statements: list[ast.stmt], route: tuple[BlockInsertion, ...]
    ) -> int:
        part = self.parts
        self.parts += 1
        body = []
        anchors = set()
        children = []

        def first_child(stmt: ast.stmt) -> BlockInsertion | None:
            chain = self.routes.get(stmt, route)
            if chain[: len(route)] != route:
                raise ValueError("placement escaped its parent")
            return chain[len(route)] if len(chain) > len(route) else None

        for placement, group in groupby(statements, first_child):
            if placement is None:
                body.extend(group)
            else:
                # Distinguish repeated uses of a target by insertion identity.
                hole = f"insert{placement.occurrence}"
                body.append(ast.parse(f"astichi_hole({hole})").body[0])
                anchors.add(body[-1])
                children.append((hole, placement, list(group)))

        names = {}
        for stmt in body:
            if stmt in anchors:
                continue
            for node in ast.walk(stmt):
                if isinstance(node, ast.stmt) and self.routes.get(node, route) != route:
                    raise ValueError("pilot cannot observe a nested control-flow hole")
                if isinstance(
                    node, (ast.arg, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
                ):
                    raise ValueError("pilot cannot observe nested definitions")
                if not isinstance(node, ast.Name):
                    continue
                index = getattr(node, "_observer_number", None)
                if index is None:
                    raise ValueError("new name without occurrence evidence")
                original = self.originals[index]
                lexical = self._lexical.get(original)
                key = Occurrence(
                    index,
                    node.id,
                    lexical.scope_id.serial if lexical else None,
                    lexical.collision_domain if lexical else None,
                )
                if key in self.pending:
                    raise ValueError("duplicated occurrence")
                names[node] = key
                self.pending[key] = original
        self.observer.define(part, ast.Module(body=body, type_ignores=[]), names)
        for hole, placement, group in children:
            child = self._suite(group, (*route, placement))
            self.observer.insert(part, hole, child)
        return part


def observe(piece: BasicComposable, function: str, observer: Observer) -> None:
    """Publish resolved names only after the real materializer succeeds."""
    if piece._already_materialized:
        raise ValueError("insertion evidence unavailable")
    trace = Trace(function, observer)
    api.materialize_composable(piece, _capture=trace)
    # These are the same live occurrences renamed by Astichi, including
    # occurrences that disappeared when a boundary marker was stripped.
    observer.resolve({key: node.id for key, node in trace.pending.items()})

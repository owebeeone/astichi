"""Observation points around the actual lexical rename, before marker removal."""

from __future__ import annotations

import ast
from typing import TYPE_CHECKING

from astichi.asttools import clone_ast
from astichi.materialize.bindings import (
    BindingCapture,
    StatementPlacement,
    _walk,
)
from astichi.observation import Composition, Input, Observation, Observer, Rename

if TYPE_CHECKING:
    from astichi.hygiene import ScopeAnalysis
    from astichi.model.basic import BasicComposable


class ObservationCapture(BindingCapture):
    def __init__(self, session: Observation, observer: Observer) -> None:
        super().__init__()
        self.session = session
        self.observer = observer
        self.pending: list[tuple[Input, ast.Name | ast.arg]] = []

    def start(self, piece: BasicComposable, tree: ast.Module) -> None:
        self.session.attach(piece, tree)
        self.fallbacks, self.supplies = self.session.selections(tree)

    def observe(self, tree: ast.Module, analysis: ScopeAnalysis) -> None:
        self.session.validate(tree)
        super().observe(tree, analysis)
        # The structural passes clone pass operands and synthesize empty
        # statements. Mark only the private template, never the client tree.
        self.originals = list(ast.walk(tree))
        self.origins = {}
        for i, copy in enumerate(ast.walk(self.template)):
            if isinstance(copy, (ast.stmt, ast.Name, ast.arg)):
                copy._astichi_input = i
            original = self.originals[i]
            vars(original).pop("_astichi_insertion", None)
            vars(original).pop("_astichi_forwarding", None)
            if hasattr(original, "_astichi_origin"):
                self.origins[original] = original._astichi_origin
                del original._astichi_origin

    def prepare(self) -> None:
        statements = []
        routes = {(): ()}
        for path, node in _walk(self.template):
            index = vars(node).pop("_astichi_input", None)
            insertion = vars(node).pop("_astichi_insertion", ())
            forwarding = vars(node).pop("_astichi_forwarding", ())
            original = self.originals[index] if index is not None else None
            if isinstance(node, ast.stmt):
                if original in self._blocks:
                    route = self._blocks[original]
                else:
                    parent = path[:-1]
                    while parent not in routes:
                        parent = parent[:-1]
                    route = routes[parent]
                routes[path] = route
                statements.append(StatementPlacement(path, route, insertion))
            if not isinstance(node, (ast.Name, ast.arg)):
                continue
            if not isinstance(original, (ast.Name, ast.arg)):
                raise ValueError(f"no observation for generated name at {path!r}")
            lexical = self._lexical.get(original)
            entry = Input(
                path,
                node.id if isinstance(node, ast.Name) else node.arg,
                vars(node).pop("_astichi_origin", None),
                lexical.scope_id.serial if lexical else None,
                lexical.collision_domain if lexical else None,
                lexical.ordinal if lexical else None,
                lexical.binding_kind.is_binding() if lexical else None,
                insertion,
                forwarding,
            )
            self.pending.append((entry, original))
        self.observer.compose(
            Composition(
                clone_ast(self.template), tuple(e for e, _ in self.pending), tuple(statements),
                tuple(self.session.insertions), self.fallbacks, self.supplies,
            )
        )

    def renamed(self) -> None:
        decisions = []
        for entry, original in self.pending:
            name = original.id if isinstance(original, ast.Name) else original.arg
            decisions.append(
                Rename(
                    entry.path,
                    name.removesuffix("__astichi_keep__"),
                    entry.name,
                    entry.scope_id,
                    entry.collision_domain,
                    entry.ordinal,
                    entry.is_binding,
                    self.origins.get(original),
                    entry.insertion,
                    entry.forwarding,
                )
            )
        self.observer.rename(tuple(decisions))

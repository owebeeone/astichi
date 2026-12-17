"""Opt-in correspondence between lexical hygiene and the executable tree."""

from __future__ import annotations

import ast
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from astichi.asttools import clone_ast
from astichi.path_resolution import extract_block_insert_shell

if TYPE_CHECKING:
    from astichi.hygiene import ScopeAnalysis
    from astichi.model.basic import BasicComposable

type TreePath = tuple[str | int, ...]


@dataclass(frozen=True, slots=True)
class BlockInsertion:
    """One contribution, distinct even for repeated uses of the same template."""

    target: str
    occurrence: int


@dataclass(frozen=True, slots=True)
class StatementPlacement:
    path: TreePath
    blocks: tuple[BlockInsertion, ...]


@dataclass(frozen=True, slots=True)
class BindingDecision:
    """Scope identities are local to this materialization."""

    path: TreePath
    emitted_name: str
    source_name: str | None
    scope_id: int | None
    collision_domain: int | None
    ordinal: int | None
    is_binding: bool | None


@dataclass(frozen=True, slots=True)
class BindingSnapshot:
    """A caller-owned AST and the decisions from that same execution."""

    _tree: ast.Module = field(repr=False)
    _template: ast.Module = field(repr=False)
    decisions: tuple[BindingDecision, ...]
    statements: tuple[StatementPlacement, ...]

    @property
    def tree(self) -> ast.Module:
        return clone_ast(self._tree)

    @property
    def template(self) -> ast.Module:
        """Normalized input immediately preceding lexical renaming. Never execute it."""
        return clone_ast(self._template)


def _walk(node: ast.AST, path: TreePath = ()) -> Iterator[tuple[TreePath, ast.AST]]:
    yield path, node
    for key, child in ast.iter_fields(node):
        if isinstance(child, ast.AST):
            yield from _walk(child, (*path, key))
        elif isinstance(child, list):
            for index, item in enumerate(child):
                if isinstance(item, ast.AST):
                    yield from _walk(item, (*path, key, index))


class BindingCapture:
    """Keep node references across the real splice and marker-stripping passes."""

    def __init__(self) -> None:
        self._blocks: dict[ast.stmt, tuple[BlockInsertion, ...]] = {}
        self._count = 0

    def start(self, piece: BasicComposable, tree: ast.Module) -> None:
        """Optional hook before pending substitutions."""

    def resolving(self, tree: ast.Module) -> None:
        """Start a pending batch."""

    def resolved(self, tree: ast.Module, names: dict[str, str]) -> None:
        """End a pending batch."""

    def prepare(self) -> None:
        """Optional hook on the normalized, unrenamed template."""

    def renamed(self) -> None:
        """Optional hook before insertions are flattened."""

    def observe(self, tree: ast.Module, analysis: ScopeAnalysis) -> None:
        self.template = clone_ast(tree)
        self._lexical = {item.node: item for item in analysis.occurrences}
        self._record(tree, ())

    def _record(self, node: ast.AST, route: tuple[BlockInsertion, ...]) -> None:
        if isinstance(node, ast.stmt):
            self._blocks[node] = route
            shell = extract_block_insert_shell(node, phase="materialize")
            if shell is not None:
                route = (*route, BlockInsertion(shell.target_name, self._count))
                self._count += 1
        for child in ast.iter_child_nodes(node):
            self._record(child, route)

    def finish(self, tree: ast.Module) -> BindingSnapshot:
        decisions = []
        statements = []
        ancestry: dict[TreePath, tuple[BlockInsertion, ...]] = {(): ()}
        for path, node in _walk(tree):
            if isinstance(node, ast.stmt):
                # Marker stripping can synthesize a pass for an empty suite.
                # Its closest surviving parent owns the resulting statement.
                route = self._blocks.get(node)
                if route is None:
                    parent = path[:-1]
                    while parent not in ancestry:
                        parent = parent[:-1]
                    route = ancestry[parent]
                ancestry[path] = route
                statements.append(StatementPlacement(path, route))
            if not isinstance(node, (ast.Name, ast.arg)):
                continue
            origin = self._lexical.get(node)
            # Marker stripping can introduce a new node (e.g. a pass).
            # Do not reconstruct its missing lexical identity by spelling.
            decisions.append(
                BindingDecision(
                    path,
                    node.id if isinstance(node, ast.Name) else node.arg,
                    origin.raw_name if origin else None,
                    origin.scope_id.serial if origin else None,
                    origin.collision_domain if origin else None,
                    origin.ordinal if origin else None,
                    origin.binding_kind.is_binding() if origin else None,
                )
            )
        return BindingSnapshot(tree, self.template, tuple(decisions), tuple(statements))

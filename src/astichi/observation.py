"""Opt-in, build-local delivery of Astichi composition decisions."""

from __future__ import annotations

import ast
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol

from astichi.asttools import clone_ast
from astichi.materialize.bindings import BindingDecision, StatementPlacement, TreePath, _walk

if TYPE_CHECKING:
    from astichi.model.basic import BasicComposable


@dataclass(frozen=True)
class Origin:
    """The occurrence in the input to one atomic binding operation."""

    operation: int
    path: TreePath


@dataclass(frozen=True)
class Substitution:
    origin: Origin
    source_name: str
    emitted_name: str
    predecessor: Origin | None = None


@dataclass(frozen=True)
class IdentifierBatch:
    operation: int
    template: ast.Module
    substitutions: tuple[Substitution, ...]


@dataclass(frozen=True)
class Input:
    """One use in the assembled program, before lexical renaming."""

    path: TreePath
    name: str
    origin: Origin | None
    scope_id: int | None
    collision_domain: int | None
    ordinal: int | None
    is_binding: bool | None


@dataclass(frozen=True)
class Composition:
    template: ast.Module
    inputs: tuple[Input, ...]
    statements: tuple[StatementPlacement, ...]


@dataclass(frozen=True, slots=True)
class Rename(BindingDecision):
    """The live occurrence's binding link survives lexical renaming."""

    origin: Origin | None


class Observer[T](Protocol):
    """Callbacks receive detached syntax. Only finish can return a result."""

    def bind_identifiers(self, batch: IdentifierBatch) -> None: ...
    def compose(self, composition: Composition) -> None: ...
    def rename(self, decisions: tuple[Rename, ...]) -> None: ...
    def finish(self, executable: ast.Module) -> T: ...


_active: ContextVar[Observation | None] = ContextVar("astichi_observation", default=None)


def current_observation() -> Observation | None:
    return _active.get()


def _names(tree: ast.Module) -> dict[TreePath, str]:
    return {
        path: node.id if isinstance(node, ast.Name) else node.arg
        for path, node in _walk(tree)
        if isinstance(node, (ast.Name, ast.arg))
    }


def _other_identifiers(tree: ast.Module) -> dict[TreePath, tuple[str | None, ...]]:
    """Detect changes outside the name/parameter vocabulary of the observer."""
    fields = {}
    for path, node in _walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            fields[path] = (node.name,)
        elif isinstance(node, ast.alias):
            fields[path] = (node.name, node.asname)
        elif isinstance(node, ast.ImportFrom):
            fields[path] = (node.module,)
        elif isinstance(node, ast.keyword) and node.arg not in {"bound", "outer_bind"}:
            fields[path] = (node.arg,)
    return fields


class Observation[T]:
    """One session. A piece is identified by object identity, never by equality."""

    def __init__(self, observer: Observer[T]) -> None:
        self._observer = observer
        self._count = 0
        self._closed = False
        # Holding the pieces also prevents id reuse during the build.
        self._pieces: dict[int, tuple[BasicComposable, dict[TreePath, Origin]]] = {}

    def _check(self) -> None:
        if self._closed or current_observation() is not self:
            raise ValueError("observation is closed or inactive")

    def _origins(self, piece: BasicComposable) -> dict[TreePath, Origin]:
        if id(piece) in self._pieces:
            return self._pieces[id(piece)][1]
        if piece.arg_bindings or piece._already_materialized:
            raise ValueError("missing binding evidence: start observation before binding")
        return {}

    def bound(
        self, source: BasicComposable, result: BasicComposable, names: Mapping[str, str]
    ) -> None:
        """Record actual results from either specialization path."""
        self._check()
        self._closed = True
        links = self._origins(source).copy()
        tree = source._tree_for_emit_or_materialize()
        self._record(tree, result._tree_for_emit_or_materialize(), names, links)
        self._pieces[id(result)] = result, links
        self._closed = False

    def pending(
        self,
        before: ast.Module,
        tree: ast.Module,
        names: Mapping[str, str],
        *,
        forwarded: bool = False,
    ) -> None:
        """Link forwarded uses resolved later by the common materializer."""
        self._check()
        self._closed = True
        links = {
            path: node._astichi_origin
            for path, node in _walk(tree)
            if hasattr(node, "_astichi_origin")
        }
        self._record(before, tree, names, links, pending=True, forwarded=forwarded)
        for path, node in _walk(tree):
            if path in links:
                node._astichi_origin = links[path]
        self._closed = False

    def _record(
        self,
        tree: ast.Module,
        result: ast.Module,
        names: Mapping[str, str],
        links: dict[TreePath, Origin],
        *,
        pending: bool = False,
        forwarded: bool = False,
    ) -> None:
        before = _names(tree)
        after = _names(result)
        if before.keys() != after.keys():
            raise ValueError("unsupported structural change during identifier binding")
        if _other_identifiers(tree) != _other_identifiers(result):
            raise ValueError("unsupported identifier outside a name or parameter occurrence")
        changes = []
        for path, old in before.items():
            new = after[path]
            key = old.removesuffix("__astichi_arg__")
            if old == new and (pending or names.get(key) != new):
                continue
            prior = links.get(path)
            if (prior is not None and not forwarded) or names.get(key) != new:
                raise ValueError(f"unexpected identifier substitution at {path!r}")
            origin = Origin(self._count, path)
            links[path] = origin
            changes.append(Substitution(origin, old, new, prior))
        if not changes and pending:
            return
        if not changes:
            raise ValueError("binding has no supported name occurrences")
        self._observer.bind_identifiers(
            IdentifierBatch(self._count, clone_ast(tree), tuple(changes))
        )
        self._count += 1

    def attach(self, piece: BasicComposable, tree: ast.Module) -> None:
        """Carry origins only on private clones through the real splice."""
        self._check()
        links = self._origins(piece)
        if links:
            found = 0
            for path, node in _walk(tree):
                if path in links:
                    if not isinstance(node, (ast.Name, ast.arg)):
                        raise ValueError(f"changed identifier path {path!r}")
                    node._astichi_origin = links[path]
                    found += 1
            if found != len(links):
                raise ValueError("lost identifier before composition")

    def remember(self, piece: BasicComposable, tree: ast.Module, *, detach: bool) -> None:
        """Index cloned occurrences by their new paths for a later use."""
        self._check()
        links = {}
        for path, node in _walk(tree):
            if hasattr(node, "_astichi_origin"):
                links[path] = node._astichi_origin
                if detach:
                    del node._astichi_origin
        self._pieces[id(piece)] = piece, links

    def finish(self, piece: BasicComposable) -> T:
        """Materialize once. The observer receives the executable only at the end."""
        from astichi.materialize.api import materialize_composable
        from astichi.materialize.observation import ObservationCapture

        self._check()
        try:
            if piece._already_materialized:
                raise ValueError("cannot observe after assembler lowering")
            capture = ObservationCapture(self, self._observer)
            result = materialize_composable(piece, _capture=capture)
            self._closed = True
            return self._observer.finish(ast.fix_missing_locations(clone_ast(result.tree)))
        finally:
            self._closed = True


@contextmanager
def observe[T](observer: Observer[T]) -> Iterator[Observation[T]]:
    """Scope identifier and build observations to the current context."""
    session = Observation(observer)
    token = _active.set(session)
    try:
        yield session
    finally:
        session._closed = True
        session._pieces.clear()
        _active.reset(token)

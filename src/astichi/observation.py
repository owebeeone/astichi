"""Opt-in, build-local delivery of Astichi composition decisions."""

from __future__ import annotations

import ast
from collections import Counter
from collections.abc import Iterable, Iterator, Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol

from astichi.asttools import clone_ast
from astichi.materialize.bindings import BindingDecision, StatementPlacement, TreePath, _walk

if TYPE_CHECKING:
    from astichi.identifier_supply import IdentifierSupply, Supplies
    from astichi.materialize.plan import IdentifierPlan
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
    supplier: int | None = None


@dataclass(frozen=True)
class IdentifierBatch:
    operation: int
    template: ast.Module
    substitutions: tuple[Substitution, ...]
    requests: tuple[tuple[str, str], ...]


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
        self._targets: dict[Origin, str] = {}
        self._finishing = False
        self._suppliers: dict[IdentifierSupply, int] = {}
        self._closed = False
        # Holding the pieces also prevents id reuse during the build.
        self._pieces: dict[int, tuple[BasicComposable, dict[TreePath, Origin]]] = {}

    def _check(self, *, during_capture: bool = False) -> None:
        if self._closed or current_observation() is not self:
            raise ValueError("observation is closed or inactive")
        if self._finishing and not during_capture:
            raise ValueError("observation completion already in progress")

    def _origins(self, piece: BasicComposable) -> dict[TreePath, Origin]:
        if id(piece) in self._pieces:
            return self._pieces[id(piece)][1]
        if piece._history_erased:
            raise ValueError("materialization erased binding history; observe the original piece")
        if piece.arg_bindings or piece._already_materialized:
            raise ValueError("missing binding evidence: start observation before binding")
        return {}

    def carry(
        self,
        source: BasicComposable,
        result: BasicComposable,
        external: Mapping[str, object] | None = None,
    ) -> None:
        """Preserve identities through copies and removal of external declarations."""
        self._check()
        links = self._origins(source)
        if links and external:
            from astichi.lowering import apply_external_bindings

            # The external operation may delete a statement, shifting
            # every subsequent path. Follow the nodes through that edit.
            replay = clone_ast(source._tree_for_emit_or_materialize())
            self.attach(source, replay)
            apply_external_bindings(replay, dict(external))
            if ast.dump(replay) != ast.dump(
                result._tree_for_emit_or_materialize()
            ) or self.origins_in([replay]) != Counter(links.values()):
                raise ValueError("external binding lost observed inputs; bind externals first")
            self.validate(replay)
            self.remember(result, replay, detach=True)
            return
        self._pieces[id(result)] = result, links.copy()

    def bound(self, source: BasicComposable, result: BasicComposable, plan: IdentifierPlan) -> None:
        self._check()
        self._closed = True
        links = self._origins(source).copy()
        for supply in result._suppliers[len(source._suppliers) :]:
            self._suppliers[supply] = self._count
        self._record(source._tree_for_emit_or_materialize(), plan, links)
        self._pieces[id(result)] = result, links
        self._closed = False

    def forward(self, supplies: Supplies, before: ast.Module, plan: IdentifierPlan) -> None:
        """A distinct operation derived from the immediate parent's requests."""
        self._check()
        self._closed = True
        links = {
            path: node._astichi_origin
            for path, node in _walk(before)
            if hasattr(node, "_astichi_origin")
        }
        suppliers = {s.key: self._suppliers[s] for s in supplies if s in self._suppliers}
        self._record(before, plan, links, suppliers=suppliers)
        for path, node in _walk(plan.tree):
            if path in links:
                node._astichi_origin = links[path]
        self._closed = False

    def _record(
        self,
        tree: ast.Module,
        plan: IdentifierPlan,
        links: dict[TreePath, Origin],
        *,
        suppliers: dict[str, int] | None = None,
    ) -> None:
        if _other_identifiers(tree) != _other_identifiers(plan.tree):
            raise ValueError("unsupported identifier outside a name or parameter occurrence")
        expected = _names(tree)
        changes = []
        requests = dict(plan.requests)
        for path, selection in plan.occurrences().items():
            old, new = selection.source, selection.target
            key = old.removesuffix("__astichi_arg__")
            prior = links.get(path)
            if (
                expected.get(path) != old
                or requests.get(key) != new
                or (prior is not None and suppliers is None)
            ):
                raise ValueError(f"unexpected identifier substitution at {path!r}")
            supplier = None
            if suppliers is not None:
                supplier = suppliers.get(key)
                if supplier is None:
                    raise ValueError(f"missing supplier for {key!r}")
            expected[path] = new
            origin = Origin(self._count, path)
            links[path] = origin
            self._targets[origin] = new
            changes.append(Substitution(origin, old, new, prior, supplier))
        if expected != _names(plan.tree):
            raise ValueError("unplanned identifier changes")
        if not changes:
            if suppliers is not None:
                return
            raise ValueError("binding has no supported name occurrences")
        self._observer.bind_identifiers(
            IdentifierBatch(self._count, clone_ast(tree), tuple(changes), plan.requests)
        )
        self._count += 1

    def validate(self, tree: ast.Module) -> None:
        for path, node in _walk(tree):
            if hasattr(node, "_astichi_origin"):
                actual = node.id if isinstance(node, ast.Name) else node.arg
                if self._targets[node._astichi_origin] != actual:
                    raise ValueError(f"unexpected identifier substitution at {path!r}")

    @staticmethod
    def origins_in(nodes: Iterable[ast.AST]) -> Counter[Origin]:
        return Counter(
            node._astichi_origin
            for root in nodes
            for node in ast.walk(root)
            if hasattr(node, "_astichi_origin")
        )

    def attach(self, piece: BasicComposable, tree: ast.Module) -> None:
        """Carry origins only on private clones through the real splice."""
        self._check(during_capture=True)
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

    def remember(
        self,
        piece: BasicComposable,
        tree: ast.Module,
        *,
        detach: bool,
    ) -> None:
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
        self._finishing = True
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
        session._suppliers.clear()
        _active.reset(token)

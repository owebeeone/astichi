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
    from astichi.materialize.branches import Site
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


type InsertionPath = tuple[int, ...]


@dataclass(frozen=True, slots=True)
class Insertion:
    """A physical use in this session. Reuse prefixes the earlier path."""

    serial: int
    source: str
    target: str | None
    order: int


@dataclass(frozen=True, slots=True)
class FallbackSelection:
    site: TreePath
    insertion: InsertionPath
    name: str
    parents: tuple[TreePath, ...]
    replacements: tuple[InsertionPath, ...]
    selected: bool


@dataclass(frozen=True, slots=True)
class SupplySite:
    origin: Origin
    owner: InsertionPath
    insertion: InsertionPath
    guards: tuple[TreePath, ...]


@dataclass(frozen=True, slots=True)
class Forwarding:
    """A reader's tentative operation and its final disposition."""

    origin: Origin
    owner: InsertionPath
    applied: bool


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
    insertion: InsertionPath = ()
    forwarding: tuple[Forwarding, ...] = ()


@dataclass(frozen=True)
class Composition:
    template: ast.Module
    inputs: tuple[Input, ...]
    statements: tuple[StatementPlacement, ...]
    insertions: tuple[Insertion, ...] = ()
    fallbacks: tuple[FallbackSelection, ...] = ()
    supplies: tuple[SupplySite, ...] = ()


@dataclass(frozen=True, slots=True)
class Rename(BindingDecision):
    """The live occurrence's binding link survives lexical renaming."""

    origin: Origin | None
    insertion: InsertionPath = ()
    forwarding: tuple[Forwarding, ...] = ()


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
        self._steps: dict[Origin, Substitution] = {}
        self._supply_by_key: dict[tuple[int, str], IdentifierSupply] = {}
        # A read renamed by a request is not one of its declarations.
        self._declared: set[Origin] = set()
        self._placements: dict[int, dict[TreePath, tuple[InsertionPath, tuple[Origin, ...]]]] = {}
        self.insertions: list[Insertion] = []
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
        if (links or self._placements.get(id(source))) and external:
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
        self._placements[id(result)] = self._placements.get(id(source), {})

    def bound(self, source: BasicComposable, result: BasicComposable, plan: IdentifierPlan) -> None:
        self._check()
        self._closed = True
        links = self._origins(source).copy()
        for supply in result._suppliers[len(source._suppliers) :]:
            self._suppliers[supply] = self._count
            self._supply_by_key[self._count, supply.key] = supply
        self._declared.update(Origin(self._count, path) for path in plan.declarations())
        self._record(source._tree_for_emit_or_materialize(), plan, links)
        self._pieces[id(result)] = result, links
        self._placements[id(result)] = self._placements.get(id(source), {})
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
        from astichi.materialize.branches import Attempt

        offered = {s.key: s for s in supplies if s in self._suppliers}
        operation = self._count
        self._record(
            before, plan, links, suppliers={k: self._suppliers[s] for k, s in offered.items()}
        )
        for path, node in _walk(plan.tree):
            if path in links:
                origin = links[path]
                node._astichi_origin = origin
                if origin.operation == operation:
                    # Keep the use that offered this step. A later copy of
                    # the reader belongs to a copy of that same use.
                    key = self._steps[origin].source_name.removesuffix("__astichi_arg__")
                    node._astichi_attempts = (
                        *getattr(node, "_astichi_attempts", ()), Attempt(origin, offered[key])
                    )
        self._closed = False

    def reissue(self, issued: Mapping[IdentifierSupply, IdentifierSupply]) -> None:
        """A physical use performs the operation of the request it copies."""
        for request, use in issued.items():
            if request in self._suppliers:
                self._suppliers[use] = self._suppliers[request]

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
            step = Substitution(origin, old, new, prior, supplier)
            changes.append(step)
            self._steps[origin] = step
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
        placements = self._placements.get(id(piece), {})
        if links or placements:
            found = 0
            for path, node in _walk(tree):
                if path in placements:
                    node._astichi_insertion, node._astichi_attempts = placements[path]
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
        placements = {}
        for path, node in _walk(tree):
            if hasattr(node, "_astichi_insertion") or hasattr(node, "_astichi_attempts"):
                placements[path] = (getattr(node, "_astichi_insertion", ()),
                                    getattr(node, "_astichi_attempts", ()))
                if detach:
                    vars(node).pop("_astichi_insertion", None)
                    vars(node).pop("_astichi_attempts", None)
            if hasattr(node, "_astichi_origin"):
                links[path] = node._astichi_origin
                if detach:
                    del node._astichi_origin
        self._pieces[id(piece)] = piece, links
        self._placements[id(piece)] = placements

    def place(
        self, tree: ast.Module, source: str, target: str | None, order: int,
        parent: InsertionPath = (),
    ) -> InsertionPath:
        """Stamp private input nodes before any of the different splice operations."""
        self._check()
        event = Insertion(len(self.insertions), source, target, order)
        self.insertions.append(event)
        prefix = (*parent, event.serial)
        for node in ast.walk(tree):
            if isinstance(node, (ast.stmt, ast.Name, ast.arg)):
                node._astichi_insertion = (*prefix, *getattr(node, "_astichi_insertion", ()))
        if callback := getattr(self._observer, "insert", None):
            self._closed = True
            callback(event)
            self._closed = False
        return prefix

    def adopt(self, tree: ast.AST) -> None:
        """Place the insert shells that fresh source brings with it.

        A recompiled assembly still shows its insertions. They have no
        history in this session, so each one becomes a physical use here.
        A synthetic root wrapper is an address and stays unplaced.
        """
        from astichi.path_resolution import ROOT_SCOPE_HOLE_PREFIX, extract_block_insert_shell

        shells = []
        for node in ast.walk(tree):
            if (isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                    and not hasattr(node, "_astichi_insertion")):
                info = extract_block_insert_shell(node, phase="build")
                if info is not None and not info.target_name.startswith(ROOT_SCOPE_HOLE_PREFIX):
                    shells.append((node, info))
        # Innermost first. Each enclosing use then prefixes what it holds.
        for node, info in reversed(shells):
            source = str(info.ref_path[-1]) if info.ref_path else node.name
            self.place(node, source, info.target_name, info.order)

    def replicate(
        self, shell: ast.AST, original: InsertionPath, source: str, target: str, order: int
    ) -> InsertionPath:
        """Another target filled by the same edge is another physical use.

        The copied statements keep their binding origins. Everything placed
        with or inside the first use moves under a serial of its own.
        """
        self._check()
        event = Insertion(len(self.insertions), source, target, order)
        self.insertions.append(event)
        prefix = (*original[:-1], event.serial)
        size = len(original)
        for node in ast.walk(shell):
            path = getattr(node, "_astichi_insertion", ())
            if path[:size] == original:
                node._astichi_insertion = (*prefix, *path[size:])
        if callback := getattr(self._observer, "insert", None):
            self._closed = True
            callback(event)
            self._closed = False
        return prefix

    def retract(self, node: ast.AST, count: int) -> None:
        """Return to the original binding. Keep the declined edge as evidence."""
        # Drop attempts that depended on an output that no longer exists.
        # Keep the declined step, which explains why its input survived.
        for index in range(count):
            origin = node._astichi_origin
            if index + 1 == count:
                attempts = node._astichi_attempts
                kept = next(i for i, attempt in enumerate(attempts) if attempt.origin == origin)
                node._astichi_attempts = attempts[:kept + 1]
            prior = self._steps[origin].predecessor
            if prior is None:
                del node._astichi_origin
            else:
                node._astichi_origin = prior

    def selections(self, tree: ast.Module) -> tuple[tuple[FallbackSelection, ...], tuple[SupplySite, ...]]:
        from astichi.materialize.branches import Selection

        inventory = Selection(tree)
        owners = {path: node._astichi_insertion for path, node in _walk(tree)
                  if hasattr(node, "_astichi_insertion")}
        owners[()] = ()
        gates = inventory.branches
        events = []
        for index, gate in enumerate(gates):
            event = FallbackSelection(
                gate.path, getattr(gate.node, "_astichi_insertion", ()), gate.key,
                tuple(gates[i].path for i in gate.parents),
                tuple(getattr(shell, "_astichi_insertion", ()) for shell in gate.overrides),
                inventory.replaced.isdisjoint((*gate.parents, index)),
            )
            gate.node._astichi_selected = event.selected
            events.append(event)
            if callback := getattr(self._observer, "select_fallback", None):
                callback(event)
        sources = []
        for site in inventory.sites:
            node = site.node
            origin = getattr(node, "_astichi_origin", None)
            route = set()
            while origin is not None:
                route.add(origin)
                step = self._steps[origin]
                if step.supplier is None and origin in self._declared:
                    key = step.source_name.removesuffix("__astichi_arg__")
                    declared = self._declaration(site, origin.operation, key)
                    if declared is not None:
                        sources.append(SupplySite(
                            origin, owners[declared], getattr(node, "_astichi_insertion", ()),
                            tuple(gates[i].path for i in site.guards),
                        ))
                origin = step.predecessor
            attempts = []
            for attempt in vars(node).pop("_astichi_attempts", ()):
                assert self._steps[attempt.origin].supplier is not None
                # Report the owner whose request the build applied here.
                attempts.append(Forwarding(
                    attempt.origin, owners[site.owner(attempt.supply)], attempt.origin in route
                ))
            node._astichi_forwarding = tuple(attempts)
        return tuple(events), tuple(sources)

    def _declaration(self, site: Site, operation: int, key: str) -> TreePath | None:
        """Locate the physical use that owns a declaration of one request.

        Every use of a bound piece repeats the operation under its own copy
        of the request. A declaration belongs to the nearest use around it.
        """
        request = self._supply_by_key[operation, key]
        matching = [
            supply for supply in getattr(site.node, "_astichi_offers", ())
            if supply.key == key and self._suppliers.get(supply) == operation
        ]
        if request.guarded and not matching:
            return None
        if not matching:
            matching = [
                supply for supply in site.owners
                if supply.key == key and self._suppliers.get(supply) == operation
            ]
        return max((site.owner(supply) for supply in matching), key=len, default=())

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
        session._supply_by_key.clear()
        session._declared.clear()
        session._steps.clear()
        session._placements.clear()
        _active.reset(token)

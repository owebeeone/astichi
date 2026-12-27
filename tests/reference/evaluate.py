"""Compute the expected outcome and routes of an assembly from its facts.

Nothing here imports Astichi or reads anything Astichi produced.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from . import rules
from .model import (
    Add,
    Assembly,
    Const,
    Expr,
    Function,
    Hole,
    If,
    Import,
    Item,
    Pass,
    Piece,
    Place,
    Position,
    Read,
    Request,
    Register,
    Return,
    Save,
    Write,
    expressions,
    walk,
)
from .outcomes import (
    Invalid,
    NoSuchHole,
    NoSuchInstance,
    NoSuchUse,
    Outcome,
    Reason,
    RefusedAtBind,
    RefusedAtBuild,
    RequestRefused,
    Returned,
    UnboundLocal,
    UnfilledHole,
    UnresolvedDemand,
)
from .rules import Clause


type Path = tuple[str, ...]
type Binding = tuple[object, ...]


@dataclass(frozen=True)
class UseId:
    """One physical use: the names on the way to it and where each was placed.

    Two uses of one instance share their names and differ in a position.
    """

    names: Path
    positions: tuple[Position | None, ...] = field(default=(), repr=False)

    @property
    def name(self) -> str:
        return self.names[-1]


class OutsideScope(Exception):
    """The assembly uses something the first version does not model."""




class _Stop(Exception):
    def __init__(self, outcome: Outcome, *clauses: Clause) -> None:
        super().__init__(outcome)
        self.outcome = outcome
        self.clauses = clauses


class _Faults:
    """What an assembly is refused for after its pieces are bound, collected to the end.

    The rules say what each fault comes to. They do not say which is
    reported when an assembly has two of different kinds, so such an
    assembly is outside the first version (M6). A fault that exists only
    because of another one is not collected.
    """

    def __init__(self) -> None:
        self.found: dict[Outcome, set[Clause]] = {}

    def add(self, outcome: Outcome, *clauses: Clause) -> None:
        self.found.setdefault(outcome, set()).update(clauses)

    def settle(self) -> _Stop | None:
        if len(self.found) > 1:
            raise OutsideScope("two kinds of fault, and no rule says which is reported")
        for outcome, clauses in self.found.items():
            return _Stop(outcome, *clauses)
        return None


@dataclass(frozen=True)
class Step:
    """One owner on a route, and whether its request acted (F4)."""

    owner: UseId
    applied: bool


@dataclass(frozen=True)
class Route:
    """A name occurrence that crosses a boundary, in tree order."""

    reader: UseId
    position: Position
    steps: tuple[Step, ...]


@dataclass(frozen=True)
class Result:
    outcome: Outcome
    routes: tuple[Route, ...] = ()
    uses: tuple[UseId, ...] = ()
    # Every default hole of every use, with whether its suite is selected (S4).
    defaults: tuple[tuple[UseId, str, bool], ...] = ()
    # Every use with a request on its piece or its edge, and how many sites it has (Q2).
    supplies: tuple[tuple[UseId, int], ...] = ()
    # The rule clauses this evaluation took.
    fired: frozenset[Clause] = frozenset()

    @property
    def selected(self) -> tuple[tuple[UseId, str], ...]:
        return tuple((use, hole) for use, hole, chosen in self.defaults if chosen)


type _Stage = type[RefusedAtBind] | type[RefusedAtBuild]


class _Facts:
    """What one piece declares, indexed once."""

    _cache: dict[int, _Facts] = {}

    def __init__(self, piece: Piece) -> None:
        self.piece = piece
        placed = list(walk(piece.items))
        self.places = {place.position: place for _, place in placed}
        self.holes = [(i, p) for i, p in placed if isinstance(i, Hole)]
        self.imports = [(i, p) for i, p in placed if isinstance(i, Import)]
        self.writes = [(i, p) for i, p in placed if isinstance(i, Write)]
        # Q2: a site is an import declaration or a pass operand.
        self.sites: dict[str, list[tuple[Import | Pass, Place]]] = {}
        for item, place in placed:
            marks = [item] if isinstance(item, Import) else [
                e for e in expressions(item) if isinstance(e, Pass)
            ]
            for mark in marks:
                self.sites.setdefault(mark.key, []).append((mark, place))
        self._refuse_what_is_not_modelled()
        self.fired: set[Clause] = set()
        self.bound: dict[str, str] = {}
        for request in piece.requests:
            self.bound = self.accept(self.bound, request, RefusedAtBind, self.fired)

    @classmethod
    def of(cls, piece: Piece) -> _Facts:
        facts = cls._cache.get(id(piece))
        if facts is None or facts.piece is not piece:
            facts = cls._cache[id(piece)] = cls(piece)
        return facts

    def _refuse_what_is_not_modelled(self) -> None:
        if any(len(place.functions) > 2 for place in self.places.values()):
            raise OutsideScope("more than two levels of function")
        for key, sites in self.sites.items():
            if len({type(mark) for mark, _ in sites}) > 1:
                raise OutsideScope(f"{key} is both imported and passed in one piece")
        suites: set[tuple[Position, str]] = set()
        for hole, place in self.holes:
            suite = (place.position[:-1], hole.name)
            if suite in suites:
                raise OutsideScope(f"two holes named {hole.name} in one suite")
            suites.add(suite)

    def accept(
        self, bound: dict[str, str], request: Request, stage: _Stage,
        fired: set[Clause], *also: Clause,
    ) -> dict[str, str]:
        """The bindings after one more request, or its refusal (Q1, Q4)."""
        targets = dict(request)
        if any(target in targets and target != key for key, target in request):
            fired.add(rules.Q1_BATCH)

        def refuse(detail: str, clause: Clause) -> _Stop:
            return _Stop(stage(RequestRefused(detail)), clause, *also)

        for key, target in request:
            if key in bound:
                if bound[key] != target:
                    raise refuse(f"{key} is already bound", rules.Q4_REBIND)
                fired.add(rules.Q4_REPEAT)
                continue
            sites = self.sites.get(key, [])
            if not sites:
                raise refuse(f"no import or pass of {key}", rules.Q4_NO_SITE)
            if all(
                isinstance(mark, Import) and mark.outer and place.functions
                for mark, place in sites
            ):
                raise refuse(f"the piece cannot bind {key}", rules.Q4_CANNOT_BIND)
            if key in bound.values():
                raise refuse(f"a completed site already reads {key}", rules.Q4_COMPLETED)
        return {**bound, **{k: t for k, t in request if k not in bound}}

    def imports_of(self, symbol: str, place: Place) -> Import | None:
        """The import whose alias reaches ``place`` (Q3)."""
        for item, declared in self.imports:
            if item.key == symbol and place.defaults[: len(declared.defaults)] == declared.defaults:
                return item
        return None


@dataclass(eq=False)
class _Use:
    """One physical use of a piece (S1). Bindings are keyed by this object."""

    name: str
    piece: Piece
    parent: _Use | None
    hole: Position | None
    # The request on the insertion edge, and every request in force on this use.
    edge: dict[str, str]
    bound: dict[str, str]
    path: Path
    # Built by an earlier save and carried into this build.
    saved: bool = False
    # The request on its edge was refused. Nothing in or below it is judged further.
    refused: bool = False
    children: dict[Position, list[tuple[tuple[int, int, int], _Use]]] = field(default_factory=dict)

    @property
    def facts(self) -> _Facts:
        return _Facts.of(self.piece)

    @property
    def id(self) -> UseId:
        positions: list[Position | None] = []
        node: _Use | None = self
        while node is not None:
            positions.append(node.hole)
            node = node.parent
        return UseId(self.path, tuple(reversed(positions)))

    def selected(self, position: Position) -> bool:
        """S4: no contribution here, and every default around it selected."""
        place = self.facts.places[position]
        return not self.children.get(position) and self.live(place)

    def live(self, place: Place) -> bool:
        """S5: nothing inside a replaced default is part of the program."""
        return all(self.selected(position) for position in place.defaults)

    def contributions(self, position: Position) -> list[_Use]:
        return [use for _, use in sorted(self.children.get(position, []), key=lambda c: c[0])]

    def scope(self, functions: tuple[Function, ...]) -> Binding:
        """The Python scope that code inside ``functions`` of this use ends up in."""
        if functions:
            return ("function", self, tuple(f.name for f in functions))
        if self.parent is None:
            return ("module",)
        assert self.hole is not None
        return self.parent.scope(self.parent.facts.places[self.hole].functions)


class _Builder:
    """Replay the builder actions into one tree of uses (S1 to S3, S7)."""

    def __init__(self, fired: set[Clause], faults: _Faults) -> None:
        self.fired = fired
        self.faults = faults
        self.instances: dict[str, Piece | _Use] = {}
        self.edges: list[Add] = []
        self.generation = 0
        # Every edge that names what is not there or reaches no use, by build and position.
        self.troubled: set[tuple[int, int]] = set()

    def run(self, assembly: Assembly) -> _Use:
        for action in assembly.actions:
            if isinstance(action, Register):
                self.fired |= _Facts.of(action.piece).fired  # Q4 refusals surface at bind
                self.instances[action.name] = action.piece
            elif isinstance(action, Add):
                if action.source == action.target[0]:
                    raise OutsideScope("an instance inserted into itself")
                self.edges.append(action)
            else:
                assert isinstance(action, Save)
                saved = self.build()
                self.instances = {action.name: saved}
                self.edges = []
                self.generation += 1
        root = self.build()
        if len(self.troubled) > 1:
            # Astichi reports the faulty edge that was added first. The rules do
            # not say when a fault is found, and one edge's fault can leave
            # another unreached. Only an assembly with one such edge is answered.
            raise OutsideScope("more than one edge is at fault or reaches no use")
        return root

    def build(self) -> _Use:
        sources = {edge.source for edge in self.edges}
        roots = [name for name in self.instances if name not in sources]
        if len(roots) != 1:
            raise OutsideScope("the first version expects exactly one root")
        if roots[0] not in self.instances:
            raise OutsideScope("the root is not registered")
        # An edge that names an unregistered instance is refused and left out.
        self.left_out = {
            ordinal for ordinal, edge in enumerate(self.edges)
            if edge.source not in self.instances or edge.target[0] not in self.instances
        }
        self.placed = set(self.left_out)
        if self.left_out:
            self.refuse(NoSuchInstance("an edge names an unregistered instance"), rules.S3_NO_INSTANCE)
        root = self.expand(roots[0], None, None, (), ())
        unreached = {o for o in range(len(self.edges)) if o not in self.placed}
        if unreached:
            self.refuse(NoSuchUse("an edge addresses no use"), rules.S3_NO_USE)
        for ordinal in self.left_out | unreached:
            if self.edges[ordinal].request:
                # Its source was never placed, so its request was never checked.
                raise OutsideScope("an edge at fault that also carries a request")
            self.troubled.add((self.generation, ordinal))
        return root

    def refuse(self, reason: Reason, *clauses: Clause) -> None:
        self.faults.add(RefusedAtBuild(reason), *clauses)

    def expand(
        self, name: str, parent: _Use | None, hole: Position | None,
        request: Request, prefix: Path,
    ) -> _Use:
        instance = self.instances[name]
        if isinstance(instance, _Use):
            if request:
                raise OutsideScope("a request on the edge that inserts a saved build")
            use = self.copy(instance, parent, hole, (*prefix, name))
        else:
            facts = _Facts.of(instance)
            if any(place.defaults for key, _ in request for _, place in facts.sites.get(key, [])):
                # Astichi's edge request does not reach such a site, and its
                # piece request does. No rule says which is meant.
                raise OutsideScope("a request on an edge for a site inside a default suite")
            # Q4 holds for a request on an edge as well. It is refused at build.
            try:
                bound = facts.accept(
                    facts.bound, request, RefusedAtBuild, self.fired, rules.Q4_EDGE
                )
            except _Stop as stop:
                self.faults.add(stop.outcome, *stop.clauses)
                request, bound, refused = (), facts.bound, True
            else:
                refused = False
            use = _Use(
                name, instance, parent, hole, dict(request), bound, (*prefix, name),
                refused=refused,
            )
        for node, address, clause in self.addresses(use, name, len(prefix)):
            for ordinal, added in enumerate(self.edges):
                if added.target != address or added.source not in self.instances:
                    continue
                holes = [(h, p) for h, p in node.facts.holes if h.name == added.hole]
                if not holes:
                    self.refuse(NoSuchHole(added.hole), rules.S3_NO_HOLE)
                    self.placed.add(ordinal)
                    self.left_out.add(ordinal)
                    continue
                if any(place.defaults for _, place in holes):
                    raise OutsideScope("an edge into a hole inside a default suite")
                if clause is not None:
                    self.fired.add(clause)
                self.placed.add(ordinal)
                for target, place in holes:
                    # S1: one use per target instance. S2: order, then age, then ordinal.
                    child = self.expand(added.source, node, place.position, added.request, node.path)
                    key = (added.order, self.generation, ordinal)
                    present = node.children.setdefault(place.position, [])
                    if node.saved and target.default is not None and not present:
                        self.fired.add(rules.S7_LATE)
                    if any(k[0] == key[0] and k[1] != key[1] for k, _ in present):
                        self.fired.add(rules.S2_TIE)
                    present.append((key, child))
        return use

    def addresses(
        self, use: _Use, name: str, start: int
    ) -> list[tuple[_Use, Path, Clause | None]]:
        """Every use this build can address under ``name``, with its address (S3).

        A saved build answers to its own name: that name, and every
        leading part of its root's full address, is the root.
        """
        if not isinstance(self.instances[name], _Use):
            return [(use, (name,), None)]
        whole = use.path[start:]
        found: list[tuple[_Use, Path, Clause | None]] = [
            (use, whole[:length], rules.S3_SAVED_ROOT) for length in range(1, len(whole))
        ]
        pending = [use]
        while pending:
            node = pending.pop()
            found.append((node, node.path[start:], rules.S3_SAVED_USE))
            pending.extend(child for kids in node.children.values() for _, child in kids)
        return found

    def copy(self, saved: _Use, parent: _Use | None, hole: Position | None, prefix: Path) -> _Use:
        use = _Use(
            saved.name, saved.piece, parent, hole, saved.edge, saved.bound,
            (*prefix, *saved.path), saved=True, refused=saved.refused,
        )
        for position, kids in saved.children.items():
            use.children[position] = [
                (key, self.copy(kid, use, position, prefix)) for key, kid in kids
            ]
        return use


def _symbol(binding: Binding) -> str:
    kind = binding[0]
    return str(binding[1] if kind == "outside" else binding[2] if kind == "local" else binding[3])


class _Program:
    """Resolve every boundary read, then run the one function (M6)."""

    def __init__(
        self, root: _Use, assembly: Assembly, fired: set[Clause], faults: _Faults
    ) -> None:
        self.root = root
        self.assembly = assembly
        self.fired = fired
        self.faults = faults
        self.values: dict[Binding, object] = {}
        self.functions: list[tuple[_Use, Function, Place]] = []
        self.frame: Binding = ("module",)
        self.shared: dict[Binding, object] = {}
        self.makes_local: set[Binding] = set()
        self.touched: set[Binding] = set()

    # -- forwarding ---------------------------------------------------

    def resolve(
        self, use: _Use, key: str, outer: bool, place: Place, *, imported: bool = True
    ) -> tuple[Binding, tuple[Step, ...]]:
        """F0 to F5: where a site of ``key`` at ``place`` in ``use`` ends up.

        An import takes a name from the piece directly around it. A piece
        that did not ask for the name itself does not hand it on. A pass
        reads the name where it stands, through any such piece.
        """
        own = use.bound.get(key)
        if own is not None:
            self.fired.add(
                rules.F0_OWN_REQUEST if key in use.facts.bound else rules.F0_EDGE_REQUEST
            )
        touched = own is not None
        symbol = own or key
        if own is None and self.find(use, place, key, note=False) is not None:
            # F0 consults nothing inside the piece, and the generated Python would
            # read the piece's own name. The decision behind F0 was about a name
            # that a request supplied. With no request the first version does not say.
            raise OutsideScope(f"a site of {key} with no request, beside the piece's own {key}")
        steps: list[Step] = []
        below, owner = use, use.parent
        asked = True
        hidden = False
        # Decided: an import takes a name only through pieces that asked. A
        # request renames the question. That the renamed name may then be
        # taken is settled only if every piece up to the request asked, and
        # the owner's own import carries the request.
        settled = True
        while owner is not None:
            assert below.hole is not None
            at = owner.facts.places[below.hole]
            target = owner.bound.get(symbol)
            if target is not None:
                # F1.1 while a site of that key is live (Q5), else F3.
                if any(owner.live(site) for _, site in owner.facts.sites.get(symbol, [])):
                    steps.append(Step(owner.id, True))
                    self.fired.add(
                        rules.F1_APPLIED if symbol in owner.facts.bound else rules.F5_APPLIED
                    )
                    symbol, touched = target, True
                    settled = settled and asked and self.asks(owner, target)
                    if hidden:
                        self.fired.add(rules.F1A_OTHER_SPELLING)
                    asked, hidden = True, False
                    below, owner = owner, owner.parent
                    continue
                steps.append(Step(owner.id, False))
                self.fired.add(rules.F3_DECLINED)
            binding = self.find(owner, at, symbol)
            if binding is not None and (asked or not imported):
                if imported and not settled:
                    raise OutsideScope(
                        f"an import takes {symbol} after a request that a piece did not ask for"
                    )
                self.fired.add(
                    rules.F1_PARAMETER if binding[0] == "parameter" else rules.F1_LOCAL
                )
                if not asked:
                    self.fired.add(rules.F1_PASS_THROUGH)
                if imported and any(step.applied for step in steps):
                    self.fired.add(rules.F1_AFTER_REQUEST)
                return binding, tuple(steps)  # F1.2
            if binding is not None:
                hidden = True  # nobody asked this piece for its name
                self.fired.add(rules.F1_IMPORT_STOPPED)
            # F1.3: the owner hands the question on only if it asked itself.
            asks = self.asks(owner, symbol)
            self.fired.add(rules.F1_HANDED_ON if asked and asks else rules.F1_CONTINUE)
            asked = asked and asks
            below, owner = owner, owner.parent  # F1.4
        if not outer and not touched:
            self.faults.add(RefusedAtBuild(UnresolvedDemand(key)), rules.F2_REFUSED)
        elif hidden:
            self.faults.add(Invalid(f"no piece on the way asked for {symbol}"), rules.F1A_INVALID)
        else:
            self.fired.add(rules.F2_OUTSIDE)
            if not outer and own is None:
                self.fired.add(rules.F2_TOUCHED)
        return ("outside", symbol), tuple(steps)

    def asks(self, owner: _Use, symbol: str) -> bool:
        """The owner itself imports this name from the piece around it.

        An import that a request completed asks for its target. It makes
        no difference whether the request was on the piece or on its edge.
        """
        return any(
            owner.live(at) and owner.bound.get(item.key, item.key) == symbol
            for item, at in owner.facts.imports
        )

    def find(self, owner: _Use, place: Place, symbol: str, *, note: bool = True) -> Binding | None:
        """The parameter or local of ``owner`` that code at ``place`` sees.

        Python's rule, innermost scope first: the function around
        ``place``, then the function around that, then piece level.
        """
        for depth in range(len(place.functions), -1, -1):
            scope = place.functions[:depth]
            if depth and symbol in scope[-1].params:
                return ("parameter", owner, tuple(f.name for f in scope), symbol)
            writes = [
                at for item, at in owner.facts.writes
                if item.symbol == symbol and at.functions == scope
                and owner.facts.imports_of(symbol, at) is None
            ]
            if any(owner.live(at) for at in writes):
                if note and depth == 0 and place.functions:
                    self.fired.add(rules.M3_PIECE_LEVEL)
                return ("local", owner, symbol, owner.scope(scope))
            if writes and note:
                self.fired.add(rules.S5_INACTIVE)
        return None

    def alias(self, use: _Use, symbol: str, place: Place) -> Import | None:
        found = use.facts.imports_of(symbol, place)
        if found is None and any(item.key == symbol for item, _ in use.facts.imports):
            self.fired.add(rules.Q3_SUITE)
        return found

    def declared(self, use: _Use, symbol: str, place: Place, *, writing: bool) -> Binding:
        """M3: what an ordinary read or a write of ``symbol`` refers to."""
        alias = self.alias(use, symbol, place)
        if alias is not None:
            return self.resolve(use, alias.key, alias.outer, place)[0]
        if writing:
            function = place.function
            if function is not None and symbol in function.params:
                self.fired.add(rules.M3_PARAMETER_WRITE)
                return ("parameter", use, tuple(f.name for f in place.functions), symbol)
            return ("local", use, symbol, use.scope(place.functions))
        own = self.find(use, place, symbol)
        if own is not None:
            return own
        if use.parent is None:
            self.fired.add(rules.X5_FREE)
            return ("outside", symbol)
        raise OutsideScope(f"a free read of {symbol} in an inserted piece")

    def routes(self) -> tuple[Route, ...]:
        """Every live name occurrence that crosses a boundary, in tree order."""
        found: list[Route] = []

        def visit(use: _Use) -> None:
            if use.refused:
                return  # what follows from a refused request is not a second fault
            for item, place in walk(use.piece.items):
                if not use.live(place):
                    continue
                for expr in expressions(item):
                    if isinstance(expr, Pass):
                        steps = self.resolve(use, expr.key, expr.outer, place, imported=False)[1]
                        found.append(Route(use.id, place.position, steps))
                    elif isinstance(expr, Read):
                        alias = self.alias(use, expr.symbol, place)
                        if alias is not None:
                            steps = self.resolve(use, alias.key, alias.outer, place)[1]
                            found.append(Route(use.id, place.position, steps))
                if isinstance(item, Write):
                    alias = self.alias(use, item.symbol, place)
                    if alias is not None:
                        steps = self.resolve(use, alias.key, alias.outer, place)[1]
                        found.append(Route(use.id, place.position, steps))
                if isinstance(item, Import) and use.facts.imports_of(item.key, place) is item:
                    self.resolve(use, item.key, item.outer, place)  # F2 holds for an unread import
                if isinstance(item, Hole):
                    children = use.contributions(place.position)
                    if not children and item.default is None:
                        self.faults.add(RefusedAtBuild(UnfilledHole(item.name)), rules.S6_UNFILLED)
                    for child in children:
                        visit(child)

        visit(self.root)
        return tuple(found)

    # -- execution ----------------------------------------------------

    def run(self) -> Outcome:
        done = self.execute(self.root, self.root.piece.items, Place())
        if done is not None or len(self.functions) != 1:
            raise OutsideScope("the first version runs exactly one function")
        use, function, place = self.functions[0]
        if len(function.params) != len(self.assembly.arguments):
            raise OutsideScope("one argument per parameter")
        body = place.inside("body", functions=(*place.functions, function))
        self.frame = use.scope(body.functions)
        for name, value in zip(function.params, self.assembly.arguments):
            self.values[("parameter", use, (function.name,), name)] = value
        self.makes_local = set(self.shared_writes(use, function.body, body))
        done = self.execute(use, function.body, body)
        return Returned(None if done is None else done[0])

    def shared_writes(self, use: _Use, items: tuple[Item, ...], within: Place) -> list[Binding]:
        """X4: outside bindings that some write in this function reaches."""
        found: list[Binding] = []
        for index, item in enumerate(items):
            place = Place((*within.position, index), within.functions, within.defaults)
            if isinstance(item, Write) and use.facts.imports_of(item.symbol, place) is not None:
                binding = self.declared(use, item.symbol, place, writing=True)
                if not self.in_frame(binding):
                    found.append(binding)
            elif isinstance(item, If):
                found += self.shared_writes(use, item.then, place.inside("then"))
                found += self.shared_writes(use, item.orelse, place.inside("else"))
            elif isinstance(item, Hole):
                children = use.contributions(place.position)
                for child in children:
                    found += self.shared_writes(child, child.piece.items, Place())
                if not children and item.default is not None:
                    suite = place.inside("default", defaults=(*place.defaults, place.position))
                    found += self.shared_writes(use, item.default, suite)
        return found

    def in_frame(self, binding: Binding) -> bool:
        if binding[0] == "parameter":
            return ("function", binding[1], binding[2]) == self.frame
        return binding[0] == "local" and binding[3] == self.frame

    def execute(
        self, use: _Use, items: tuple[Item, ...], within: Place
    ) -> tuple[object] | None:
        for index, item in enumerate(items):
            place = Place((*within.position, index), within.functions, within.defaults)
            if isinstance(item, Function):
                if self.frame == ("module",):
                    self.functions.append((use, item, place))
            elif isinstance(item, Write):
                value = self.value(use, item.value, place)
                if self.alias(use, item.symbol, place) is not None:
                    self.fired.add(rules.X3_SHARED)
                self.store(self.declared(use, item.symbol, place, writing=True), value)
            elif isinstance(item, Return):
                if isinstance(item.value, tuple):
                    return (tuple(self.value(use, e, place) for e in item.value),)
                return (self.value(use, item.value, place),)
            elif isinstance(item, If):
                chosen = ("then", item.then) if self.value(use, item.test, place) else ("else", item.orelse)
                done = self.execute(use, chosen[1], place.inside(chosen[0]))
                if done is not None:
                    return done
            elif isinstance(item, Hole):
                children = use.contributions(place.position)
                if children:
                    if item.default is not None:
                        self.fired.add(rules.S4_REPLACED)
                    for child in children:
                        done = self.execute(child, child.piece.items, Place())
                        if done is not None:
                            return done
                elif item.default is not None:
                    self.fired.add(rules.S4_SELECTED)
                    suite = place.inside("default", defaults=(*place.defaults, place.position))
                    done = self.execute(use, item.default, suite)
                    if done is not None:
                        return done
        return None

    def value(self, use: _Use, expr: Expr, place: Place) -> object:
        if isinstance(expr, Const):
            return expr.value
        if isinstance(expr, Pass):
            return self.load(self.resolve(use, expr.key, expr.outer, place, imported=False)[0])
        return self.load(self.declared(use, expr.symbol, place, writing=False))

    def load(self, binding: Binding) -> object:
        self.touched.add(binding)
        if binding in self.makes_local:  # X4
            if binding not in self.shared:
                raise _Stop(UnboundLocal(_symbol(binding)), rules.X4_UNBOUND)
            self.fired.add(rules.X4_LOCAL)
            return self.shared[binding]
        if binding[0] == "outside":
            if binding[1] not in self.assembly.outside:
                raise OutsideScope(f"no outside value for {binding[1]}")
            return self.values.get(binding, self.assembly.outside[binding[1]])
        if binding not in self.values:
            if binding[0] == "local" and binding[3] == ("module",):
                raise OutsideScope(f"the module-level name {binding[2]} is read before it is written")
            raise _Stop(UnboundLocal(_symbol(binding)), rules.X4_UNBOUND)
        return self.values[binding]

    def store(self, binding: Binding, value: object) -> None:
        self.touched.add(binding)
        if binding in self.makes_local:
            self.shared[binding] = value
        else:
            self.values[binding] = value

    def note_private_locals(self) -> None:
        """X1 is in play when a local shares its spelling with another binding."""
        spelled: dict[str, set[Binding]] = {}
        for binding in self.touched:
            spelled.setdefault(_symbol(binding), set()).add(binding)
        if any(
            len(found) > 1 and any(binding[0] == "local" for binding in found)
            for found in spelled.values()
        ):
            self.fired.add(rules.X1_PRIVATE)


def evaluate(assembly: Assembly) -> Result:
    """The outcome, routes, uses and default selections the rules give."""
    fired: set[Clause] = set()
    faults = _Faults()
    try:
        root = _Builder(fired, faults).run(assembly)
        program = _Program(root, assembly, fired, faults)
        routes = program.routes()
        refused = faults.settle()
        if refused is not None:
            raise refused
    except _Stop as stop:
        return Result(stop.outcome, fired=frozenset(fired | set(stop.clauses)))
    try:
        outcome = program.run()
    except _Stop as stop:
        outcome = stop.outcome  # the build stands, the call fails
        fired |= set(stop.clauses)
    program.note_private_locals()
    uses: list[UseId] = []
    defaults: list[tuple[UseId, str, bool]] = []
    supplies: list[tuple[UseId, int]] = []
    writers: set[int] = set()
    pending = [root]
    while pending:
        use = pending.pop()
        uses.append(use.id)
        sites = sum(len(use.facts.sites.get(key, [])) for key in use.bound)
        if sites:
            supplies.append((use.id, sites))
        if any(use.facts.imports_of(w.symbol, at) is None for w, at in use.facts.writes):
            if id(use.piece) in writers:
                fired.add(rules.S1_TWO_USES)
            writers.add(id(use.piece))
        for hole, place in use.facts.holes:
            if hole.default is not None:
                defaults.append((use.id, hole.name, use.selected(place.position)))
            pending.extend(use.contributions(place.position))
    return Result(
        outcome, routes,
        tuple(sorted(uses, key=lambda use: use.names)),
        tuple(sorted(defaults, key=lambda entry: (entry[0].names, entry[1]))),
        tuple(sorted(supplies, key=lambda entry: entry[0].names)),
        frozenset(fired),
    )

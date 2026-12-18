"""Compute the expected outcome and routes of an assembly from its facts.

Nothing here imports Astichi or reads anything Astichi produced.
"""

from __future__ import annotations

from dataclasses import dataclass, field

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
    Register,
    Return,
    Save,
    Write,
    expressions,
    walk,
)


@dataclass(frozen=True)
class Returned:
    value: object


@dataclass(frozen=True)
class RefusedAtBind:
    reason: str = field(default="", compare=False)


@dataclass(frozen=True)
class RefusedAtBuild:
    reason: str = field(default="", compare=False)


@dataclass(frozen=True)
class UnboundLocal:
    symbol: str = field(default="", compare=False)


@dataclass(frozen=True)
class Invalid:
    """The author's mistake, not Astichi's: an import nobody answered.

    An import takes its name from the piece directly around it. When
    that piece neither has the name nor asked for it, the name comes
    from elsewhere. It cannot then also be a parameter or local of a
    function further out.
    """

    reason: str = field(default="", compare=False)


type Outcome = Returned | RefusedAtBind | RefusedAtBuild | UnboundLocal | Invalid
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
    def __init__(self, outcome: Outcome) -> None:
        super().__init__(outcome)
        self.outcome = outcome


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
    selected: tuple[tuple[UseId, str], ...] = ()
    # Every default hole and every site of a piece request, live or not (C4).
    defaults: int = 0
    supplies: int = 0


class _Facts:
    """What one piece declares, indexed once."""

    _cache: dict[int, _Facts] = {}

    def __init__(self, piece: Piece) -> None:
        self.piece = piece
        self.places = dict((place.position, place) for _, place in walk(piece.items))
        self.holes = [(i, p) for i, p in walk(piece.items) if isinstance(i, Hole)]
        self.imports = [(i, p) for i, p in walk(piece.items) if isinstance(i, Import)]
        self.writes = [(i, p) for i, p in walk(piece.items) if isinstance(i, Write)]
        # Q2: a site is an import declaration or a pass operand.
        self.sites: dict[str, list[tuple[Import | Pass, Place]]] = {}
        for item, place in walk(piece.items):
            marks = [item] if isinstance(item, Import) else [
                e for e in expressions(item) if isinstance(e, Pass)
            ]
            for mark in marks:
                self.sites.setdefault(mark.key, []).append((mark, place))
        self.bound = self._bind()

    @classmethod
    def of(cls, piece: Piece) -> _Facts:
        facts = cls._cache.get(id(piece))
        if facts is None or facts.piece is not piece:
            facts = cls._cache[id(piece)] = cls(piece)
        return facts

    def _bind(self) -> dict[str, str]:
        """Apply the piece's requests in order, or refuse (Q1, Q4)."""
        bound: dict[str, str] = {}
        for request in self.piece.requests:
            for key, target in request:
                if key in bound:
                    if bound[key] != target:
                        raise _Stop(RefusedAtBind(f"{key} is already bound"))
                    continue
                sites = self.sites.get(key, [])
                if not sites:
                    raise _Stop(RefusedAtBind(f"no import or pass of {key}"))
                if all(
                    isinstance(mark, Import) and mark.outer and place.functions
                    for mark, place in sites
                ):
                    raise _Stop(RefusedAtBind(f"the piece cannot bind {key}"))
                if key in bound.values():
                    raise _Stop(RefusedAtBind(f"a completed site already reads {key}"))
            bound.update((k, t) for k, t in request if k not in bound)
        return bound

    def imports_of(self, symbol: str, place: Place) -> Import | None:
        """The import whose alias reaches ``place`` (Q3)."""
        for item, declared in self.imports:
            if item.key == symbol and place.defaults[: len(declared.defaults)] == declared.defaults:
                return item
        return None

    def writes_plainly(self, symbol: str, place: Place) -> bool:
        return any(
            item.symbol == symbol
            and declared.functions == place.functions
            and self.imports_of(symbol, declared) is None
            for item, declared in self.writes
        )


@dataclass(eq=False)
class _Use:
    """One physical use of a piece (S1)."""

    name: str
    piece: Piece
    parent: _Use | None
    hole: Position | None
    edge: dict[str, str]
    path: Path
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
        return all(self.selected(position) for position in place.defaults)

    def active(self) -> bool:
        """S5: a use inside a replaced default is not part of the program."""
        if self.parent is None:
            return True
        assert self.hole is not None
        return self.parent.live(self.parent.facts.places[self.hole]) and self.parent.active()

    def contributions(self, position: Position) -> list[_Use]:
        return [use for _, use in sorted(self.children.get(position, []), key=lambda c: c[0])]

    def scope(self, place: Place) -> Binding:
        """The Python function this code ends up in."""
        if place.functions:
            return ("function", self.path, tuple(f.name for f in place.functions))
        if self.parent is None:
            return ("module",)
        assert self.hole is not None
        return self.parent.scope(self.parent.facts.places[self.hole])


class _Builder:
    """Replay the builder actions into one tree of uses (S1 to S3, S7)."""

    def __init__(self) -> None:
        self.instances: dict[str, Piece | _Use] = {}
        self.edges: list[Add] = []
        self.generation = 0

    def run(self, assembly: Assembly) -> _Use:
        for action in assembly.actions:
            if isinstance(action, Register):
                _Facts.of(action.piece)  # Q4 refusals surface at bind
                self.instances[action.name] = action.piece
            elif isinstance(action, Add):
                self.edges.append(action)
            else:
                assert isinstance(action, Save)
                saved = self.build()
                self.instances = {action.name: saved}
                self.edges = []
                self.generation += 1
        return self.build()

    def build(self) -> _Use:
        sources = {edge.source for edge in self.edges}
        roots = [name for name in self.instances if name not in sources]
        if len(roots) != 1:
            raise OutsideScope("the first version expects exactly one root")
        for edge in self.edges:
            if edge.source not in self.instances or edge.target[0] not in self.instances:
                raise _Stop(RefusedAtBuild("unknown instance"))
        self.placed: set[int] = set()
        root = self.expand(roots[0], None, None, {}, ())
        if len(self.placed) != len(self.edges):
            raise _Stop(RefusedAtBuild("an edge found no target"))
        return root

    def expand(
        self, name: str, parent: _Use | None, hole: Position | None,
        edge: dict[str, str], prefix: Path,
    ) -> _Use:
        instance = self.instances[name]
        if isinstance(instance, _Use):
            use = self.copy(instance, parent, hole, edge, (*prefix, name))
        else:
            use = _Use(name, instance, parent, hole, edge, (*prefix, name))
        for node, address in self.addresses(use, name, len(prefix)):
            for ordinal, added in enumerate(self.edges):
                if added.target != address:
                    continue
                positions = [p.position for h, p in node.facts.holes if h.name == added.hole]
                if not positions:
                    raise _Stop(RefusedAtBuild(f"no hole {added.hole}"))
                self.placed.add(ordinal)
                for position in positions:
                    # S1: one use per target instance. S2: order, then age, then ordinal.
                    child = self.expand(added.source, node, position, dict(added.request), node.path)
                    key = (added.order, self.generation, ordinal)
                    node.children.setdefault(position, []).append((key, child))
        return use

    def addresses(self, use: _Use, name: str, start: int) -> list[tuple[_Use, Path]]:
        """Every use this build can address under ``name``, with its address (S3)."""
        if not isinstance(self.instances[name], _Use):
            return [(use, (name,))]
        found = []
        pending = [use]
        while pending:
            node = pending.pop()
            found.append((node, node.path[start:]))
            pending.extend(child for kids in node.children.values() for _, child in kids)
        return found

    def copy(
        self, saved: _Use, parent: _Use | None, hole: Position | None,
        edge: dict[str, str], prefix: Path,
    ) -> _Use:
        use = _Use(saved.name, saved.piece, parent, hole, edge or saved.edge, (*prefix, *saved.path))
        for position, kids in saved.children.items():
            use.children[position] = [
                (key, self.copy(kid, use, position, kid.edge, prefix)) for key, kid in kids
            ]
        return use


class _Program:
    """Resolve every boundary read, then run the one function (M6)."""

    def __init__(self, root: _Use, assembly: Assembly) -> None:
        self.root = root
        self.assembly = assembly
        self.values: dict[Binding, object] = {}
        self.functions: list[tuple[_Use, Function, Place]] = []
        self.frame: Binding = ("module",)
        self.shared: dict[Binding, object] = {}
        self.makes_local: set[Binding] = set()

    # -- forwarding ---------------------------------------------------

    def resolve(
        self, use: _Use, key: str, outer: bool, *, imported: bool = True
    ) -> tuple[Binding, tuple[Step, ...]]:
        """F0 to F5: where a site of ``key`` in ``use`` ends up.

        An import takes a name from the piece directly around it. A piece
        that did not ask for the name itself does not hand it on. A pass
        reads the name where it stands, through any such piece.
        """
        symbol = use.facts.bound.get(key) or use.edge.get(key)
        touched = symbol is not None
        symbol = symbol or key
        steps: list[Step] = []
        below, owner = use, use.parent
        asked = True
        hidden = False
        while owner is not None:
            assert below.hole is not None
            place = owner.facts.places[below.hole]
            target = owner.facts.bound.get(symbol) or owner.edge.get(symbol)
            if target is not None:
                # F1.1 while a site of that key is live (Q5), else F3.
                if any(owner.live(at) for _, at in owner.facts.sites.get(symbol, [])):
                    steps.append(Step(owner.id, True))
                    symbol, touched = target, True
                    asked, hidden = True, False
                    below, owner = owner, owner.parent
                    continue
                steps.append(Step(owner.id, False))
            binding = self.visible(owner, place, symbol)
            if binding is not None and (asked or not imported):
                return binding, tuple(steps)  # F1.3
            if binding is not None:
                hidden = True  # nobody asked this piece for its name
            # F1.2: the owner hands the question on only if it asked itself.
            asked = asked and self.asks(owner, symbol)
            below, owner = owner, owner.parent  # F1.4
        if not outer and not touched:
            raise _Stop(RefusedAtBuild(f"unresolved demand for {key}"))  # F2
        if hidden:
            raise _Stop(Invalid(f"no piece on the way asked for {symbol}"))
        return ("outside", symbol), tuple(steps)

    def asks(self, owner: _Use, symbol: str) -> bool:
        """The owner itself imports this name from the piece around it."""
        return any(
            owner.live(at) and (
                (item.key == symbol and symbol not in owner.facts.bound)
                or owner.facts.bound.get(item.key) == symbol
            )
            for item, at in owner.facts.imports
        )

    def visible(self, owner: _Use, place: Place, symbol: str) -> Binding | None:
        """A parameter or local of ``owner`` that a hole at ``place`` can see."""
        for depth in range(len(place.functions), 0, -1):
            if symbol in place.functions[depth - 1].params:
                names = tuple(f.name for f in place.functions[:depth])
                return ("parameter", owner.path, names, symbol)
        if any(
            item.symbol == symbol and owner.live(at) and at.functions == place.functions
            and owner.facts.imports_of(symbol, at) is None
            for item, at in owner.facts.writes
        ):
            return ("local", owner.path, symbol, owner.scope(place))
        return None

    def declared(self, use: _Use, symbol: str, place: Place, *, writing: bool) -> Binding:
        """M3: what an ordinary read or a write of ``symbol`` refers to."""
        alias = use.facts.imports_of(symbol, place)
        if alias is not None:
            return self.resolve(use, alias.key, alias.outer)[0]
        own = self.visible(use, place, symbol)
        if own is not None and own[0] == "parameter":
            return own
        if writing or use.facts.writes_plainly(symbol, place):
            return ("local", use.path, symbol, use.scope(place))
        if use.parent is None:
            return ("outside", symbol)  # X5
        raise OutsideScope(f"a free read of {symbol} in an inserted piece")

    def routes(self) -> tuple[Route, ...]:
        """Every live name occurrence that crosses a boundary, in tree order."""
        found: list[Route] = []

        def visit(use: _Use) -> None:
            for item, place in walk(use.piece.items):
                if not use.live(place):
                    continue
                for expr in expressions(item):
                    if isinstance(expr, Pass):
                        found.append(Route(
                            use.id, place.position,
                            self.resolve(use, expr.key, expr.outer, imported=False)[1],
                        ))
                    elif isinstance(expr, Read):
                        alias = use.facts.imports_of(expr.symbol, place)
                        if alias is not None:
                            steps = self.resolve(use, alias.key, alias.outer)[1]
                            found.append(Route(use.id, place.position, steps))
                if isinstance(item, Write):
                    alias = use.facts.imports_of(item.symbol, place)
                    if alias is not None:
                        steps = self.resolve(use, alias.key, alias.outer)[1]
                        found.append(Route(use.id, place.position, steps))
                if isinstance(item, Import) and use.facts.imports_of(item.key, place) is item:
                    self.resolve(use, item.key, item.outer)  # F2 also holds for an unread import
                if isinstance(item, Hole):
                    children = use.contributions(place.position)
                    if not children and item.default is None:
                        raise _Stop(RefusedAtBuild(f"hole {item.name} is unfilled"))  # S6
                    for child in children:
                        if child.active():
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
        self.frame = use.scope(body)
        for name, value in zip(function.params, self.assembly.arguments):
            self.values[("parameter", use.path, (function.name,), name)] = value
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
                children = [c for c in use.contributions(place.position) if use.live(place)]
                for child in children:
                    found += self.shared_writes(child, child.piece.items, Place())
                if not children and item.default is not None and use.live(place):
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
                self.store(self.declared(use, item.symbol, place, writing=True),
                           self.value(use, item.value, place))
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
                    for child in children:
                        done = self.execute(child, child.piece.items, Place())
                        if done is not None:
                            return done
                elif item.default is not None:
                    suite = place.inside("default", defaults=(*place.defaults, place.position))
                    done = self.execute(use, item.default, suite)
                    if done is not None:
                        return done
        return None

    def value(self, use: _Use, expr: Expr, place: Place) -> object:
        if isinstance(expr, Const):
            return expr.value
        if isinstance(expr, Pass):
            return self.load(self.resolve(use, expr.key, expr.outer, imported=False)[0])
        return self.load(self.declared(use, expr.symbol, place, writing=False))

    def load(self, binding: Binding) -> object:
        if binding in self.makes_local:  # X4
            if binding not in self.shared:
                raise _Stop(UnboundLocal(str(binding[-1])))
            return self.shared[binding]
        if binding[0] == "outside":
            if binding[1] not in self.assembly.outside:
                raise OutsideScope(f"no outside value for {binding[1]}")
            return self.values.get(binding, self.assembly.outside[binding[1]])
        if binding not in self.values:
            raise _Stop(UnboundLocal(str(binding[2] if binding[0] == "local" else binding[-1])))
        return self.values[binding]

    def store(self, binding: Binding, value: object) -> None:
        if binding in self.makes_local:
            self.shared[binding] = value
        else:
            self.values[binding] = value


def evaluate(assembly: Assembly) -> Result:
    """The outcome, routes, uses and selected defaults the rules give."""
    try:
        root = _Builder().run(assembly)
        program = _Program(root, assembly)
        routes = program.routes()
    except _Stop as stop:
        return Result(stop.outcome)
    try:
        outcome = program.run()
    except _Stop as stop:
        outcome = stop.outcome  # the build stands, the call fails
    uses: list[UseId] = []
    selected: list[tuple[UseId, str]] = []
    defaults = supplies = 0
    pending = [root]
    while pending:
        use = pending.pop()
        if not use.active():
            continue
        uses.append(use.id)
        supplies += sum(len(use.facts.sites.get(key, [])) for key in use.facts.bound)
        for hole, place in use.facts.holes:
            if hole.default is not None:
                defaults += 1
                if use.selected(place.position):
                    selected.append((use.id, hole.name))
            pending.extend(use.contributions(place.position))
    return Result(
        outcome, routes,
        tuple(sorted(uses, key=lambda use: use.names)),
        tuple(sorted(selected, key=lambda pair: (pair[0].names, pair[1]))),
        defaults, supplies,
    )

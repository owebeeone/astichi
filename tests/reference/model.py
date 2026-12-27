"""The facts an author supplies: pieces, requests and builder actions.

Symbols are the only names (M1). A piece is identified by object
identity, because one bound piece may be registered more than once.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Const:
    """A literal. Each plain write in a case carries its own (M2)."""

    value: int | bool


@dataclass(frozen=True)
class Read:
    """An ordinary read of a symbol the piece declares (M3)."""

    symbol: str


@dataclass(frozen=True)
class Pass:
    """One read through the boundary. It creates no alias (M3)."""

    key: str
    outer: bool = False


type Expr = Const | Read | Pass


@dataclass(frozen=True)
class Import:
    """A declaration. It makes ``key`` an alias in the piece (M3)."""

    key: str
    outer: bool = False


@dataclass(frozen=True)
class Write:
    """A write of a symbol: shared when the piece imports it, else local."""

    symbol: str
    value: Expr


@dataclass(frozen=True)
class Return:
    value: Expr | tuple[Expr, ...]


@dataclass(frozen=True)
class Hole:
    """A plain hole, or one with a default suite."""

    name: str
    default: tuple[Item, ...] | None = None


@dataclass(frozen=True)
class If:
    test: Const | Read
    then: tuple[Item, ...]
    orelse: tuple[Item, ...] = ()


@dataclass(frozen=True)
class Function:
    name: str
    params: tuple[str, ...]
    body: tuple[Item, ...]


type Item = Import | Write | Return | Hole | If | Function
type Request = tuple[tuple[str, str], ...]


@dataclass(frozen=True, eq=False)
class Piece:
    """An ordered list of items and the requests made on it so far (M4)."""

    items: tuple[Item, ...]
    requests: tuple[Request, ...] = ()

    def bind(self, **targets: str) -> Piece:
        """Record one request. The evaluator decides whether it is refused (Q4)."""
        return Piece(self.items, (*self.requests, tuple(sorted(targets.items()))))


@dataclass(frozen=True)
class Register:
    name: str
    piece: Piece


@dataclass(frozen=True)
class Add:
    """Insert ``source`` into ``hole`` of the use or instance at ``target``.

    A one-element target names an instance registered in this build. A
    longer target addresses a use inside a saved build by the names on
    the way to it. A saved build also answers to its own name: that
    name, and every leading part of its root's full address, is its
    root (S3).
    """

    target: tuple[str, ...]
    hole: str
    source: str
    order: int = 0
    request: Request = ()


@dataclass(frozen=True)
class Save:
    """Build what exists and register the result under ``name`` (M5)."""

    name: str


type Action = Register | Add | Save


@dataclass(frozen=True)
class Assembly:
    """Ordered builder actions, the outside bindings and the call (M5, M6)."""

    actions: tuple[Action, ...]
    outside: Mapping[str, int] = field(default_factory=dict)
    arguments: tuple[int | bool, ...] = ()


type Position = tuple[int | str, ...]


@dataclass(frozen=True)
class Place:
    """Where an item sits inside its piece.

    ``position`` tells two equal items apart, such as one hole name in
    both arms of a conditional.
    """

    position: Position = ()
    functions: tuple[Function, ...] = ()
    defaults: tuple[Position, ...] = ()

    @property
    def function(self) -> Function | None:
        return self.functions[-1] if self.functions else None

    def inside(self, part: str, **changes: object) -> Place:
        return Place((*self.position, part), **{
            "functions": self.functions, "defaults": self.defaults, **changes,
        })


def walk(items: tuple[Item, ...], within: Place = Place()) -> Iterator[tuple[Item, Place]]:
    """Every item of a piece with the functions and default suites around it."""
    for index, item in enumerate(items):
        place = Place((*within.position, index), within.functions, within.defaults)
        yield item, place
        if isinstance(item, Function):
            yield from walk(item.body, place.inside("body", functions=(*place.functions, item)))
        elif isinstance(item, If):
            yield from walk(item.then, place.inside("then"))
            yield from walk(item.orelse, place.inside("else"))
        elif isinstance(item, Hole) and item.default is not None:
            yield from walk(
                item.default, place.inside("default", defaults=(*place.defaults, place.position))
            )


def expressions(item: Item) -> tuple[Expr, ...]:
    if isinstance(item, Write):
        return (item.value,)
    if isinstance(item, Return):
        return item.value if isinstance(item.value, tuple) else (item.value,)
    if isinstance(item, If):
        return (item.test,)
    return ()

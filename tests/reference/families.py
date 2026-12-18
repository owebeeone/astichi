"""Bounded families of assemblies, generated from the facts alone.

Each generator yields a stable name and an assembly. Nothing here imports
Astichi or says what the outcome should be: the evaluator decides that.
"""

from __future__ import annotations

from collections.abc import Iterator
from itertools import product

from .cases import EMPTY, OUTSIDE, fn
from .model import (
    Action,
    Add,
    Assembly,
    Const,
    Function,
    Hole,
    Import,
    Item,
    Pass,
    Piece,
    Read,
    Register,
    Return,
    Save,
    Write,
)

type Named = tuple[str, Assembly]

# Family A: a chain of owners, each renaming some of three names at once.
MAPS: dict[str, dict[str, str]] = {
    "I": {"x": "x"},
    "XY": {"x": "y", "y": "x"},
    "YZ": {"y": "z", "z": "y"},
}
_ALL_THREE = Piece((Return((Pass("x", True), Pass("y", True), Pass("z", True))),))


def _owner(word: str) -> Piece:
    mapping = MAPS[word]
    return Piece((*(Import(key) for key in mapping), Hole("a"))).bind(**mapping)


def composed(words: tuple[str, ...]) -> tuple[int, int, int]:
    """Family A by arithmetic: apply the maps from the inside out.

    This is a second derivation, independent of the evaluator's walk.
    """
    names = ["x", "y", "z"]
    for word in reversed(words):  # words run outermost first
        names = [MAPS[word].get(name, name) for name in names]
    return tuple(OUTSIDE[name] for name in names)  # type: ignore[return-value]


def chains(max_depth: int = 4) -> Iterator[tuple[str, Assembly, tuple[str, ...]]]:
    """Every word of maps up to ``max_depth``, shared or fresh, at every save point."""
    for depth in range(1, max_depth + 1):
        for words in product(MAPS, repeat=depth):
            for shared in (False, True):
                if shared and len(set(words)) == depth:
                    continue  # nothing to share
                for cut in range(depth + 2):
                    name = f"chain {'-'.join(words)} {'shared' if shared else 'fresh'} cut{cut}"
                    yield name, _chain(words, shared, cut), words


def _chain(words: tuple[str, ...], shared: bool, cut: int) -> Assembly:
    """``cut`` 0 is one build. ``cut`` k saves once k owners are in place.

    The last cut saves after the reader has been added as well.
    """
    pieces: dict[str, Piece] = {}
    owners = [
        pieces.setdefault(word, _owner(word)) if shared else _owner(word) for word in words
    ]
    actions: list[Action] = [Register("Root", fn(Hole("top")))]
    address: tuple[str, ...] = ("Root",)
    hole = "top"
    saved = False
    for index, owner in enumerate(owners, 1):
        name = f"O{index}"
        actions += [Register(name, owner), Add(address if saved else address[-1:], hole, name)]
        if saved:
            address, saved = (name,), False
        else:
            address = (*address, name)
        hole = "a"
        if cut == index:
            actions.append(Save("Saved"))
            address, saved = ("Saved", *address), True
    actions += [Register("Leaf", _ALL_THREE), Add(address if saved else address[-1:], hole, "Leaf")]
    if cut == len(words) + 1:
        actions.append(Save("Saved"))
    return Assembly(tuple(actions), OUTSIDE, ())


# Family B: one function, a writer and a reader of one spelling.
_HOSTS: dict[str, tuple[tuple[str, ...], tuple[Item, ...]]] = {
    "plain": ((), ()),
    "parameter": (("renamed",), ()),
    "local": ((), (Write("renamed", Const(3)),)),
}
_WRITERS = {
    "private": Piece((Write("renamed", Const(5)),)),
    "shared": Piece((Import("renamed", outer=True), Write("renamed", Const(5)))),
}


def _reader(kind: str) -> Piece:
    if kind == "bound pass":
        return Piece((Return(Pass("x")),)).bind(x="renamed")
    if kind == "bound import":
        return Piece((Import("x"), Return(Read("x")))).bind(x="renamed")
    if kind == "outer pass":
        return Piece((Return(Pass("renamed", outer=True)),))
    assert kind == "outer import"
    return Piece((Import("renamed", outer=True), Return(Read("renamed"))))


READERS = ("bound pass", "bound import", "outer pass", "outer import")


def writers() -> Iterator[Named]:
    """A writer and a reader of one spelling, in every arrangement."""
    for host, writer, reader, layout, first, wrapped in product(
        _HOSTS, _WRITERS, READERS, ("one hole", "two holes"), ("writer", "reader"), (False, True)
    ):
        params, before = _HOSTS[host]
        holes = (Hole("a"),) if layout == "one hole" else (Hole("a"), Hole("b"))
        pieces = {
            # A wrapped pair sits in one hole of the function.
            "Host": Piece((Function("fn", params, (*before, *(holes[:1] if wrapped else holes))),)),
            "Writer": _WRITERS[writer],
            "Reader": _reader(reader),
        }
        actions: list[Action] = [Register(n, p) for n, p in pieces.items()]
        target = "Host"
        if wrapped:
            # A transparent wrapper between the function and the reader.
            actions.append(Register("Wrap", Piece(holes)))
            target = "Wrap"
        early, late = ("Writer", "Reader") if first == "writer" else ("Reader", "Writer")
        if layout == "one hole":
            actions += [Add((target,), "a", early, 0), Add((target,), "a", late, 1)]
        else:
            actions += [Add((target,), "a", early), Add((target,), "b", late)]
        if wrapped:
            actions.append(Add(("Host",), "a", "Wrap"))
        name = f"writer {host}/{writer}/{reader}/{layout}/{first} first{'/wrapped' if wrapped else ''}"
        yield name, Assembly(tuple(actions), OUTSIDE, (7,) * len(params))


# Family C: one request repeated on nested layers, with any defaults replaced.
def defaults(max_depth: int = 3) -> Iterator[Named]:
    for depth in range(1, max_depth + 1):
        for replaced in product((False, True), repeat=depth):
            for shared, late in product((False, True), repeat=2):
                if shared and depth == 1:
                    continue
                marks = "".join("r" if gone else "k" for gone in replaced)
                name = f"defaults {marks} {'shared' if shared else 'fresh'}{' late' if late else ''}"
                yield name, _layers(replaced, shared, late)


def _layers(replaced: tuple[bool, ...], shared: bool, late: bool) -> Assembly:
    def layer() -> Piece:
        suite = (Write("temp", Pass("cost")),)
        return Piece((Hole("load", suite), Hole("inner"))).bind(cost="price")

    one = layer()
    actions: list[Action] = [Register("Top", fn(Hole("top"), params=("cost",)))]
    path: tuple[str, ...] = ("Top",)
    hole = "top"
    for index in range(1, len(replaced) + 1):
        name = f"L{index}"
        actions += [Register(name, one if shared else layer()), Add(path[-1:], hole, name)]
        path, hole = (*path, name), "inner"
    actions += [
        Register("Reader", Piece((Return(Pass("cost", outer=True)),))),
        Add(path[-1:], "inner", "Reader"),
    ]
    if late:
        actions.append(Save("Saved"))
    for index, gone in enumerate(replaced, 1):
        if gone:
            where = ("Saved", *path[: index + 1]) if late else (f"L{index}",)
            actions += [Register(f"E{index}", EMPTY), Add(where, "load", f"E{index}")]
    return Assembly(tuple(actions), OUTSIDE, (7,))


def everything() -> Iterator[Named]:
    for name, built, _ in chains():
        yield name, built
    yield from writers()
    yield from defaults()

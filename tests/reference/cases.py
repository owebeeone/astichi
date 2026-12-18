"""The recorded witnesses as facts, each with the outcome the rules give.

Expected outcomes are written by hand from Astichi Lean
`dev-docs/ReferenceWitnesses.md`. They are never read off Astichi.
"""

from __future__ import annotations

from dataclasses import dataclass

from .evaluate import Outcome, RefusedAtBind, RefusedAtBuild, Returned, UnboundLocal
from .model import (
    Action,
    Add,
    Assembly,
    Const,
    Function,
    Hole,
    If,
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

OUTSIDE = {"x": 11, "y": 22, "renamed": 23, "z": 33, "price": 41}
EMPTY = Piece(())


@dataclass(frozen=True)
class Case:
    name: str
    assembly: Assembly
    expected: Outcome
    # Astichi is known to give a different answer today.
    open: bool = False
    # Astichi's observer is known to refuse this build.
    unobserved: bool = False


def fn(*body: Item, params: tuple[str, ...] = ()) -> Piece:
    return Piece((Function("fn", params, body),))


def default(name: str, *suite: Item) -> Hole:
    return Hole(name, suite)


def assembly(pieces: dict[str, Piece], *actions: Action, args: tuple[int | bool, ...] = ()) -> Assembly:
    return Assembly((*(Register(n, p) for n, p in pieces.items()), *actions), OUTSIDE, args)


def add(target: str, hole: str, source: str, order: int = 0, **request: str) -> Add:
    return Add(tuple(target.split(".")), hole, source, order, tuple(sorted(request.items())))


OUTER_COST = Piece((Return(Pass("cost", outer=True)),))
OUTER_X = Piece((Return(Pass("x", outer=True)),))
ALL: list[Case] = []


def case(
    name: str, expected: Outcome, built: Assembly, *, open: bool = False, unobserved: bool = False
) -> None:
    ALL.append(Case(name, built, expected, open, unobserved))


def named(name: str) -> Case:
    (found,) = [c for c in ALL if c.name == name]
    return found


# -- one owner, one default ------------------------------------------------

def _host(*before: Item) -> Piece:
    return fn(*before, default("load", Write("temp", Pass("cost"))), Hole("read"),
              params=("cost",)).bind(cost="price")


case("discarded default", Returned(7), assembly(
    {"Host": _host(), "Reader": OUTER_COST, "Empty": EMPTY},
    add("Host", "read", "Reader"), add("Host", "load", "Empty"), args=(7,)))
case("default selected", Returned(41), assembly(
    {"Host": _host(), "Reader": OUTER_COST}, add("Host", "read", "Reader"), args=(7,)))
case("second live declaration", Returned(41), assembly(
    {"Host": _host(Write("extra", Pass("cost"))), "Reader": OUTER_COST, "Empty": EMPTY},
    add("Host", "read", "Reader"), add("Host", "load", "Empty"), args=(7,)))

# -- one bound layer used twice (F1) ---------------------------------------

_TOP = fn(Hole("top"), params=("cost",))
_LAYER = Piece((default("load", Write("temp", Pass("cost"))), Hole("inner"))).bind(cost="price")
_NEST = (add("Top", "top", "A"), add("A", "inner", "B"))

case("nested reuse, B replaced", Returned(41), assembly(
    {"Top": _TOP, "A": _LAYER, "B": _LAYER, "Reader": OUTER_COST, "Empty": EMPTY},
    *_NEST, add("B", "inner", "Reader"), add("B", "load", "Empty"), args=(7,)))
case("nested reuse, both replaced", Returned(7), assembly(
    {"Top": _TOP, "A": _LAYER, "B": _LAYER, "Reader": OUTER_COST, "Empty": EMPTY, "Other": EMPTY},
    *_NEST, add("B", "inner", "Reader"), add("B", "load", "Empty"), add("A", "load", "Other"),
    args=(7,)))
case("nested reuse, separate layers", Returned(41), assembly(
    {"Top": _TOP, "A": _LAYER, "B": Piece(_LAYER.items).bind(cost="price"),
     "Reader": OUTER_COST, "Empty": EMPTY},
    *_NEST, add("B", "inner", "Reader"), add("B", "load", "Empty"), args=(7,)))
case("nested reuse, saved before the reader", Returned(41), assembly(
    {"Top": _TOP, "A": _LAYER, "B": _LAYER}, *_NEST, Save("Saved"),
    Register("Reader", OUTER_COST), Register("Empty", EMPTY),
    add("Saved.Top.A.B", "inner", "Reader"), add("Saved.Top.A.B", "load", "Empty"), args=(7,)))
case("nested reuse, saved after the reader", Returned(41), assembly(
    {"Top": _TOP, "A": _LAYER, "B": _LAYER, "Reader": OUTER_COST},
    *_NEST, add("B", "inner", "Reader"), Save("Saved"),
    Register("Empty", EMPTY), add("Saved.Top.A.B", "load", "Empty"), args=(7,)))

# -- one swap used twice (older P0-1) --------------------------------------

_ROOT = fn(Hole("top"))
_SWAP = Piece((Import("x"), Import("y"), Hole("a"))).bind(x="y", y="x")

case("swap twice, one build", Returned(11), assembly(
    {"Root": _ROOT, "A": _SWAP, "B": _SWAP, "Leaf": OUTER_X},
    add("Root", "top", "A"), add("A", "a", "B"), add("B", "a", "Leaf")))
case("swap twice, saved before the reader", Returned(11), assembly(
    {"Root": _ROOT, "A": _SWAP, "B": _SWAP}, add("Root", "top", "A"), add("A", "a", "B"),
    Save("Saved"), Register("Leaf", OUTER_X), add("Saved.Root.A.B", "a", "Leaf")))
# One swap, reached through a saved build that is inserted and saved again.
case("single swap behind two wrappers", Returned(22), assembly(
    {"Core": fn(Import("x"), Import("y"), Hole("a")).bind(x="y", y="x")}, Save("Saved"),
    Register("Root", Piece((Hole("b"),))), add("Root", "b", "Saved"), Save("Top"),
    Register("Leaf", OUTER_X), add("Top.Root.Saved.Core", "a", "Leaf")))

# -- imports inside a default (F2, F3) -------------------------------------

_CONDITIONAL = fn(default("load", If(Const(True), (Import("x"),))), Hole("read")).bind(x="y")

case("conditional import, selected", Returned(22), assembly(
    {"Host": _CONDITIONAL, "Reader": OUTER_X}, add("Host", "read", "Reader")))
case("conditional import, replaced", Returned(11), assembly(
    {"Host": _CONDITIONAL, "Reader": OUTER_X, "Empty": EMPTY},
    add("Host", "read", "Reader"), add("Host", "load", "Empty")))

_INNER = Function("g", (), (Import("x"), Return(Read("x"))))
for _params, _args, _value in (((), (), 11), (("x",), (100,), 100)):
    _nested = fn(default("load", _INNER), Return(Read("x")), params=_params).bind(x="y")
    _label = "parameter" if _params else "free name"
    case(f"nested definition, {_label}, selected", Returned(_value),
         assembly({"Host": _nested}, args=_args))
    case(f"nested definition, {_label}, replaced", Returned(_value),
         assembly({"Host": _nested, "Empty": EMPTY}, add("Host", "load", "Empty"), args=_args))

# -- one edge into two targets (F4) ----------------------------------------

_TWO = fn(If(Read("flag"), (Hole("a"),), (Hole("a"),)), params=("flag",))
_XLAYER = Piece((default("load", Write("temp", Pass("x"))), Hole("inner"))).bind(x="y")
for _flag in (True, False):
    case(f"two targets, flag {str(_flag).lower()}", Returned(22), assembly(
        {"Host": _TWO, "Layer": _XLAYER, "Read": OUTER_X},
        add("Host", "a", "Layer"), add("Layer", "inner", "Read"), args=(_flag,)))

# -- a sole root saved again, then its default replaced (F6) ---------------

_SOLE = fn(default("load", Write("temp", Pass("x"))), Hole("a")).bind(x="y")
for _saves, _address in (((), "Host"), (("Mid",), "Mid.Host"), (("Mid", "Final"), "Final.Mid.Host")):
    case(f"late fill after {len(_saves)} saves", Returned(11), assembly(
        {"Host": _SOLE, "Reader": OUTER_X}, add("Host", "a", "Reader"),
        *(Save(name) for name in _saves), Register("Empty", EMPTY), add(_address, "load", "Empty")))

# -- supply sites and nested defaults (F7, F11) ----------------------------

case("supply sites", Returned(22), assembly(
    {"Host": fn(Import("x"), Write("temp", Read("x")), Hole("a")).bind(x="y"), "Reader": OUTER_X},
    add("Host", "a", "Reader")))
_NESTED_DEFAULT = fn(default("a", default("b", Write("w", Const(1)))), Return(Const(0)))
case("nested default, untouched", Returned(0), assembly({"P": _NESTED_DEFAULT}))
case("nested default, outer replaced", Returned(0), assembly(
    {"P": _NESTED_DEFAULT, "Empty": EMPTY}, add("P", "a", "Empty")))

# -- private writers beside bound reads (older P0s) ------------------------

_BODY = fn(Hole("a"))
_WRITER = Piece((Write("renamed", Const(5)),))
_SHARED = Piece((Import("renamed", outer=True), Write("renamed", Const(5))))
_READERS = {
    "pass": Piece((Return(Pass("x")),)).bind(x="renamed"),
    "import": Piece((Import("x"), Return(Read("x")))).bind(x="renamed"),
}
for _form, _reader in _READERS.items():
    for _first in ("writer", "reader"):
        case(f"sibling private writer, {_form} reader, {_first} first", Returned(23), assembly(
            {"Host": _BODY, "Writer": _WRITER, "Reader": _reader},
            add("Host", "a", "Writer", 0 if _first == "writer" else 1),
            add("Host", "a", "Reader", 1 if _first == "writer" else 0)))
case("shared writer before the read", Returned(5), assembly(
    {"Host": _BODY, "Writer": _SHARED, "Reader": _READERS["pass"]},
    add("Host", "a", "Writer", 0), add("Host", "a", "Reader", 1)))
case("shared writer after the read", UnboundLocal(), assembly(
    {"Host": _BODY, "Writer": _SHARED, "Reader": _READERS["pass"]},
    add("Host", "a", "Writer", 1), add("Host", "a", "Reader", 0)))
case("parameter wins over a private writer", Returned(7), assembly(
    {"Host": fn(Hole("a"), params=("renamed",)), "Writer": _WRITER, "Reader": _READERS["pass"]},
    add("Host", "a", "Writer", 0), add("Host", "a", "Reader", 1), args=(7,)))

_CHILD = Piece((Import("x"), Hole("b"))).bind(x="y")
_LEAVES = {
    "pass": OUTER_X,
    "import": Piece((Import("x", outer=True), Return(Read("x")))),
}
for _form, _leaf in _LEAVES.items():
    for _first in ("writer", "reader"):
        case(f"private writer at a saved hole, {_form} reader, {_first} first", Returned(22), assembly(
            {"Host": _BODY, "Child": _CHILD}, add("Host", "a", "Child"), Save("Saved"),
            Register("Writer", Piece((Write("y", Const(5)),))), Register("Leaf", _leaf),
            add("Saved.Host.Child", "b", "Writer", 0 if _first == "writer" else 1),
            add("Saved.Host.Child", "b", "Leaf", 1 if _first == "writer" else 0)))

# -- owners supplying names --------------------------------------------------

_IMPORTING = Piece((Import("x"), Hole("a"))).bind(x="y")
case("function outer import", Returned(22), assembly(
    {"Host": _IMPORTING, "Child": fn(Import("x", outer=True), Return(Read("x")))},
    add("Host", "a", "Child")))
case("function outer pass", Returned(22), assembly(
    {"Host": _IMPORTING, "Child": fn(Return(Pass("x", outer=True)))}, add("Host", "a", "Child")))
case("explicit request wins over a parameter", Returned(22), assembly(
    {"Host": fn(Write("v", Pass("x")), Hole("a"), params=("x",)).bind(x="y"), "Reader": OUTER_X},
    add("Host", "a", "Reader"), args=(7,)))
case("parameter without a request", Returned(7), assembly(
    {"Host": fn(Hole("a"), params=("x",)), "Reader": OUTER_X}, add("Host", "a", "Reader"), args=(7,)))

_SUPPLIER = fn(Write("v", Pass("x")), Hole("a")).bind(x="renamed")
case("pass supplier, pass reader", Returned(23), assembly(
    {"Host": _SUPPLIER, "Child": Piece((Return(Pass("slot")),)).bind(slot="x")},
    add("Host", "a", "Child")))
case("pass supplier, import reader", Returned(23), assembly(
    {"Host": _SUPPLIER, "Child": Piece((Import("slot"), Return(Read("slot")))).bind(slot="x")},
    add("Host", "a", "Child")))
case("edge redirect of a bound read", Returned(23), assembly(
    {"Top": fn(Hole("v")), "H": Piece((Import("x"), Hole("a"))),
     "Child": Piece((Return(Pass("slot")),)).bind(slot="x")},
    add("H", "a", "Child"), add("Top", "v", "H", x="renamed")), unobserved=True)

# -- refusals ----------------------------------------------------------------

case("second redirect, direct", RefusedAtBind(), assembly(
    {"P": fn(Return((Pass("x"), Pass("y")))).bind(x="y").bind(y="z")}))
case("bind selecting nothing", RefusedAtBind(), assembly(
    {"P": fn(Import("x", outer=True), Return(Read("x"))).bind(x="y")}))

# -- the open cases: Astichi gives another answer today ---------------------

_OUTER = Piece((Import("x"), Hole("f"))).bind(x="renamed")
case("outer import beside a same-spelled local", Returned(23), assembly(
    {"Outer": _OUTER,
     "Fn": fn(Import("x", outer=True), Write("renamed", Const(5)), Return(Read("x")))},
    add("Outer", "f", "Fn")), open=True)
case("a function's local and a read bound into it", Returned(23), assembly(
    {"Outer": _OUTER,
     "Fn": fn(Import("x", outer=True), Hole("a"), Write("renamed", Const(5)),
              Return(Pass("k"))).bind(k="renamed"),
     "Leaf": Piece((Import("x", outer=True), Write("z", Read("x"))))},
    add("Outer", "f", "Fn"), add("Fn", "a", "Leaf")), open=True)

# Found by the generated families. The check for unfilled holes goes by name,
# so the function's own hole b passes because Wrap's hole b is filled.
case("an unfilled hole beside a filled one of the same name", RefusedAtBuild(), assembly(
    {"Host": fn(Hole("a"), Hole("b")), "Wrap": Piece((Hole("b"),)),
     "Leaf": Piece((Return(Const(1)),))},
    add("Host", "a", "Wrap"), add("Wrap", "b", "Leaf")), open=True)
case("an unfilled hole", RefusedAtBuild(), assembly(
    {"Host": fn(Hole("a"), Hole("b")), "Leaf": Piece((Return(Const(1)),))},
    add("Host", "a", "Leaf")))

# Found while building the renderer. The second save of a sole root removes
# the level that the path to an inner use has to pass through.
case("a use below a sole root saved twice", Returned(22), assembly(
    {"Root": _ROOT, "A": _SWAP}, add("Root", "top", "A"), Save("Mid"), Save("Final"),
    Register("Leaf", OUTER_X), add("Final.Mid.Root.A", "a", "Leaf")), open=True)

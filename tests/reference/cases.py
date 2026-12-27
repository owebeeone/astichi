"""The recorded witnesses as facts, each with the outcome the rules give.

Expected outcomes are written by hand from Astichi Lean
`dev-docs/ReferenceWitnesses.md`. They are never read off Astichi.
`astichi=` on a case records what Astichi does where that differs. It
is bookkeeping of a known difference, and no expectation comes from it.
"""

from __future__ import annotations

from dataclasses import dataclass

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
from .outcomes import (
    ConflictingDemands,
    Invalid,
    NoSuchInstance,
    Outcome,
    RefusedAtBind,
    RefusedAtBuild,
    RequestRefused,
    Returned,
    UnboundLocal,
    Unexpected,
    NoSuchHole,
    NoSuchUse,
    UnfilledHole,
    UnresolvedDemand,
)

OUTSIDE = {"x": 11, "y": 22, "renamed": 23, "z": 33, "price": 41}
EMPTY = Piece(())


@dataclass(frozen=True)
class Case:
    name: str
    assembly: Assembly
    expected: Outcome
    # What Astichi does today, where that is not what the rules give. This is
    # bookkeeping of a known difference. No expectation is ever taken from it.
    astichi: Outcome | Unexpected | None = None
    # The entry in Astichi Lean `dev-docs/ReferenceFindings.md` that records it.
    finding: int | None = None
    # Astichi's observer is known to refuse this build.
    unobserved: bool = False

    @property
    def open(self) -> bool:
        """Astichi is known to give another answer than the rules."""
        return self.astichi is not None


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
    name: str, expected: Outcome, built: Assembly, *,
    astichi: Outcome | Unexpected | None = None, finding: int | None = None,
    unobserved: bool = False,
) -> None:
    assert (astichi is None) == (finding is None), "a known difference names its finding"
    assert astichi is not None or not isinstance(expected, Invalid), name
    ALL.append(Case(name, built, expected, astichi, finding, unobserved))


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


def _late(saves: tuple[str, ...], address: str) -> Assembly:
    return assembly(
        {"Host": _SOLE, "Reader": OUTER_X}, add("Host", "a", "Reader"),
        *(Save(name) for name in saves), Register("Empty", EMPTY), add(address, "load", "Empty"))


case("late fill after 0 saves", Returned(11), _late((), "Host"))
case("late fill after 1 saves", Returned(11), _late(("Mid",), "Mid.Host"))
# A saved build answers to the name it was saved under (S3).
case("late fill after 1 saves, by the saved name", Returned(11), _late(("Mid",), "Mid"))
case("late fill after 2 saves, by the saved name", Returned(11), _late(("Mid", "Final"), "Final"))
case("late fill after 2 saves, by both saved names", Returned(11),
     _late(("Mid", "Final"), "Final.Mid"))
# The full address of a root saved twice. Astichi refuses it.
case("late fill after 2 saves", Returned(11), _late(("Mid", "Final"), "Final.Mid.Host"),
     astichi=RefusedAtBuild(NoSuchUse()), finding=4)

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
case("shared writer after the read", UnboundLocal("renamed"), assembly(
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

case("second redirect, direct", RefusedAtBind(RequestRefused()), assembly(
    {"P": fn(Return((Pass("x"), Pass("y")))).bind(x="y").bind(y="z")}))
case("bind selecting nothing", RefusedAtBind(RequestRefused()), assembly(
    {"P": fn(Import("x", outer=True), Return(Read("x"))).bind(x="y")}))

# -- the open cases: Astichi gives another answer today ---------------------

_OUTER = Piece((Import("x"), Hole("f"))).bind(x="renamed")
case("outer import beside a same-spelled local", Returned(23), assembly(
    {"Outer": _OUTER,
     "Fn": fn(Import("x", outer=True), Write("renamed", Const(5)), Return(Read("x")))},
    add("Outer", "f", "Fn")), astichi=Returned(11), finding=5)
case("a function's local and a read bound into it", Returned(23), assembly(
    {"Outer": _OUTER,
     "Fn": fn(Import("x", outer=True), Hole("a"), Write("renamed", Const(5)),
              Return(Pass("k"))).bind(k="renamed"),
     "Leaf": Piece((Import("x", outer=True), Write("z", Read("x"))))},
    add("Outer", "f", "Fn"), add("Fn", "a", "Leaf")), astichi=UnboundLocal("renamed"), finding=6)

# Filling Wrap's hole b must leave the function's own hole b unresolved.
case("an unfilled hole beside a filled one of the same name", RefusedAtBuild(UnfilledHole()), assembly(
    {"Host": fn(Hole("a"), Hole("b")), "Wrap": Piece((Hole("b"),)),
     "Leaf": Piece((Return(Const(1)),))},
    add("Host", "a", "Wrap"), add("Wrap", "b", "Leaf")))
case("an unfilled hole", RefusedAtBuild(UnfilledHole()), assembly(
    {"Host": fn(Hole("a"), Hole("b")), "Leaf": Piece((Return(Const(1)),))},
    add("Host", "a", "Leaf")))

# Found while building the renderer. The second save of a sole root removes
# the level that the path to an inner use has to pass through.
case("a use below a sole root saved twice", Returned(22), assembly(
    {"Root": _ROOT, "A": _SWAP}, add("Root", "top", "A"), Save("Mid"), Save("Final"),
    Register("Leaf", OUTER_X), add("Final.Mid.Root.A", "a", "Leaf")),
    astichi=RefusedAtBuild(NoSuchUse()), finding=4)

# -- one piece used twice (S1) -------------------------------------------------
# Each use has its own locals. The second use reads its own local before
# writing it, whatever the first use wrote.

_TWICE_HOST = fn(Write("s", Const(False)), Hole("a"), Hole("b"), Return(Const(0)))
_OWN_READ = Piece((Import("s", outer=True), If(Read("s"), (Return(Read("t")),)),
                   Write("t", Const(5)), Write("s", Const(True))))
case("one instance in two holes, reading its own local", UnboundLocal("t"), assembly(
    {"Host": _TWICE_HOST, "C": _OWN_READ}, add("Host", "a", "C"), add("Host", "b", "C")))
case("two instances of one piece, reading their own local", UnboundLocal("t"), assembly(
    {"Host": _TWICE_HOST, "C1": _OWN_READ, "C2": _OWN_READ},
    add("Host", "a", "C1"), add("Host", "b", "C2")))

_CHILD_READ = Piece((Import("s", outer=True), If(Read("s"), (Hole("r"),)),
                     Write("v", Const(5)), Write("s", Const(True))))
_READ_V = Piece((Return(Pass("v", outer=True)),))
case("one instance in two holes, a child reading its local", UnboundLocal("v"), assembly(
    {"Host": _TWICE_HOST, "W": _CHILD_READ, "R": _READ_V},
    add("Host", "a", "W"), add("Host", "b", "W"), add("W", "r", "R")),
    astichi=Returned(5), finding=10)
case("two instances of one piece, a child reading their local", UnboundLocal("v"), assembly(
    {"Host": _TWICE_HOST, "W1": _CHILD_READ, "W2": _CHILD_READ, "R1": _READ_V, "R2": _READ_V},
    add("Host", "a", "W1"), add("Host", "b", "W2"), add("W1", "r", "R1"), add("W2", "r", "R2")),
    astichi=Returned(5), finding=10)

# -- what a piece declares (M3, S5) ----------------------------------------------

_DEFAULT_WRITE = fn(default("d", Write("x", Const(5))), Return(Read("x")))
case("a write inside a selected default declares the local", Returned(5),
     assembly({"Root": _DEFAULT_WRITE}))
case("a write inside a replaced default declares nothing", Returned(11), assembly(
    {"Root": _DEFAULT_WRITE, "Empty": EMPTY}, add("Root", "d", "Empty")))

case("a piece-level local read in the piece's function", Returned(5), assembly(
    {"Root": Piece((Write("x", Const(5)), Function("fn", (), (Return(Read("x")),))))}))
_LEVEL = Piece((Write("renamed", Const(5)), Function("fn", (), (Hole("a"),))))
_READ_RENAMED = Piece((Return(Pass("renamed", outer=True)),))
case("a piece-level local read from a hole in the function", Returned(5), assembly(
    {"Root": _LEVEL, "Leaf": _READ_RENAMED}, add("Root", "a", "Leaf")))
case("a piece-level local of an inserted piece", Returned(5), assembly(
    {"Root": Piece((Hole("m"),)), "P": _LEVEL, "Leaf": _READ_RENAMED},
    add("Root", "m", "P"), add("P", "a", "Leaf")))

# -- requests (Q4) ------------------------------------------------------------------

case("an identical request twice", Returned(22), assembly(
    {"P": fn(Write("v", Pass("x")), Return(Read("v"))).bind(x="y").bind(x="y")}))
case("a second target for a bound key", RefusedAtBind(RequestRefused()), assembly(
    {"P": fn(Return(Pass("x"))).bind(x="y").bind(x="z")}))
case("a request for a key the piece does not have", RefusedAtBind(RequestRefused()), assembly(
    {"P": fn(Return(Pass("x", outer=True))).bind(q="y")}))

# -- requests on an edge (Q4, F5) ------------------------------------------------------

_HOLDER = fn(Hole("v"))
_PLAIN = Piece((Return(Pass("x")),))
_BOUND = Piece((Return(Pass("x")),)).bind(x="y")
case("an edge request completes a plain pass", Returned(22), assembly(
    {"Top": _HOLDER, "H": _PLAIN}, add("Top", "v", "H", x="y")))
case("an edge request completes a piece-level outer import", Returned(22), assembly(
    {"Top": _HOLDER, "H": Piece((Import("x", outer=True), Return(Read("x"))))},
    add("Top", "v", "H", x="y")))
case("an edge request exchanges two keys", Returned((22, 11)), assembly(
    {"Top": _HOLDER, "H": Piece((Return((Pass("x"), Pass("y"))),))},
    add("Top", "v", "H", x="y", y="x")))
case("an edge request for a key with no site", RefusedAtBuild(RequestRefused()), assembly(
    {"Top": _HOLDER, "H": OUTER_X}, add("Top", "v", "H", nokey="y")))
case("an edge request for a key the piece already bound", RefusedAtBuild(RequestRefused()),
     assembly({"Top": _HOLDER, "H": _BOUND}, add("Top", "v", "H", x="z")))
case("an edge request for what a completed site reads", RefusedAtBuild(RequestRefused()),
     assembly({"Top": _HOLDER, "H": Piece((Return((Pass("x"), Pass("y"))),)).bind(x="y")},
              add("Top", "v", "H", y="z")))
case("an edge request on a piece with no site of its key", RefusedAtBuild(RequestRefused()),
     assembly({"Top": _HOLDER, "M": Piece((Hole("b"),)), "Leaf": OUTER_X},
              add("Top", "v", "M", x="z"), add("M", "b", "Leaf")))

# An import that a request completed asks for its target, on the piece or on the edge.
_ASKED_TOP = fn(Hole("v"), params=("renamed",))
_ASKING_CHILD = Piece((Import("renamed", outer=True), Return(Read("renamed"))))
case("a wrapper asks through a request on the piece", Returned(7), assembly(
    {"Top": _ASKED_TOP, "H": Piece((Import("k"), Hole("a"))).bind(k="renamed"),
     "Child": _ASKING_CHILD},
    add("Top", "v", "H"), add("H", "a", "Child"), args=(7,)))
case("a wrapper asks through a request on its edge", Returned(7), assembly(
    {"Top": _ASKED_TOP, "H": Piece((Import("k"), Hole("a"))), "Child": _ASKING_CHILD},
    add("Top", "v", "H", k="renamed"), add("H", "a", "Child"), args=(7,)))

# -- who may take a name (F1, F1a) -----------------------------------------------------

_WRAP = Piece((Hole("b"),))
case("a wrapper that imports the name hands it on", Returned(7), assembly(
    {"Top": _ASKED_TOP, "Wrap": Piece((Import("renamed", outer=True), Hole("b"))),
     "Child": _ASKING_CHILD},
    add("Top", "v", "Wrap"), add("Wrap", "b", "Child"), args=(7,)))
case("an import nobody answered", Invalid(), assembly(
    {"Top": _ASKED_TOP, "Wrap": _WRAP, "Child": _ASKING_CHILD},
    add("Top", "v", "Wrap"), add("Wrap", "b", "Child"), args=(7,)),
    astichi=Unexpected(NameError), finding=2)
case("a plain pass answered by its owner's request", Returned(22), assembly(
    {"Top": _HOLDER, "Host": Piece((Import("x"), Hole("a"))).bind(x="y"), "Child": _PLAIN},
    add("Top", "v", "Host"), add("Host", "a", "Child")))

# -- targets (S3) -------------------------------------------------------------------------

# Each of these has one fault only. The function's own hole is filled.
case("an edge into a hole that is not there", RefusedAtBuild(NoSuchHole()), assembly(
    {"Top": _HOLDER, "Leaf": OUTER_X, "Extra": EMPTY},
    add("Top", "v", "Leaf"), add("Top", "nowhere", "Extra")))

# -- clauses no earlier witness reached ----------------------------------------------------

case("an untouched plain pass", RefusedAtBuild(UnresolvedDemand()), assembly(
    {"P": fn(Return(Pass("x")))}),
    astichi=Returned(11), finding=11)
case("an untouched plain import in a child", RefusedAtBuild(UnresolvedDemand()), assembly(
    {"Top": _HOLDER, "Leaf": Piece((Import("x"), Return(Read("x"))))}, add("Top", "v", "Leaf")),
    astichi=Returned(11), finding=11)

_COUNT = fn(Write("v", Const(0)), Hole("a"), Return(Read("v")))


def _set(value: int) -> Piece:
    return Piece((Import("v", outer=True), Write("v", Const(value))))


case("two contributions at one order", Returned(2), assembly(
    {"Host": _COUNT, "One": _set(1), "Two": _set(2)},
    add("Host", "a", "One"), add("Host", "a", "Two")))
case("a saved contribution and a later one at one order", Returned(2), assembly(
    {"Host": _COUNT, "One": _set(1)}, add("Host", "a", "One"), Save("Saved"),
    Register("Two", _set(2)), add("Saved.Host", "a", "Two")),
    astichi=Returned(1), finding=12)

case("a pass under an owner's own local", Returned(5), assembly(
    {"Top": _ASKED_TOP, "L": Piece((Write("renamed", Const(5)), Hole("b"))),
     "Leaf": _READ_RENAMED},
    add("Top", "v", "L"), add("L", "b", "Leaf"), args=(7,)),
    astichi=Returned(7), finding=13)
case("a shared write behind a piece that did not ask", Returned(5), assembly(
    {"Host": fn(Hole("a"), Return(Read("y"))), "Wrap": _WRAP,
     "Writer": Piece((Import("y", outer=True), Write("y", Const(5))))},
    add("Host", "a", "Wrap"), add("Wrap", "b", "Writer")),
    astichi=Unexpected(NameError), finding=14)
# The root form of finding 6. A name that a request supplied never denotes a
# binding inside the piece, so the walk starts past the root (F0).
case("a root's local and its own bound read", Returned(23), assembly(
    {"P": fn(Write("renamed", Const(5)), Return(Pass("k"))).bind(k="renamed")}),
    astichi=Returned(5), finding=6)

# -- added by the second review -------------------------------------------------

# After a request, an import takes the name that request yields, provided every
# piece up to the request asked and the owner's own import carries the request.
_RENAMING_OWNER = Piece((Import("x"), Hole("a"))).bind(x="renamed")
_IMPORT_X = Piece((Import("x", outer=True), Return(Read("x"))))
case("an import takes a parameter after an importing owner's request", Returned(7), assembly(
    {"Top": _ASKED_TOP, "O": _RENAMING_OWNER, "Leaf": _IMPORT_X},
    add("Top", "v", "O"), add("O", "a", "Leaf"), args=(7,)))
# A local of the old spelling was skipped before the request renamed the question.
case("a name skipped before a request does not count", Returned(22), assembly(
    {"Top": _HOLDER, "O": Piece((Import("c"), Hole("a"))).bind(c="y"),
     "M": Piece((Write("c", Const(5)), Hole("h"))), "W": _WRAP,
     "Leaf": Piece((Import("c", outer=True), Return(Read("c"))))},
    add("Top", "v", "O"), add("O", "a", "M"), add("M", "h", "W"), add("W", "b", "Leaf")))
case("a write of a parameter's symbol", Returned(5), assembly(
    {"P": fn(Write("x", Const(5)), Return(Read("x")), params=("x",))}, args=(7,)))

# A replaced default does not run. The write in it is read afterwards.
_COUNTED_DEFAULT = fn(Write("v", Const(0)), default("d", Write("v", Const(9))), Return(Read("v")))
case("a default whose write is read, kept", Returned(9), assembly({"P": _COUNTED_DEFAULT}))
case("a default whose write is read, replaced", Returned(0), assembly(
    {"P": _COUNTED_DEFAULT, "Empty": EMPTY}, add("P", "d", "Empty")))

# Edges that name what is not there (S3).
case("an edge from an instance that is not registered", RefusedAtBuild(NoSuchInstance()),
     Assembly((Register("Top", _HOLDER), Register("Leaf", OUTER_X),
               Add(("Top",), "v", "Leaf"), Add(("Top",), "v", "Ghost")), OUTSIDE, ()))
case("an edge to an address with no use", RefusedAtBuild(NoSuchUse()), assembly(
    {"Top": _HOLDER, "Leaf": OUTER_X, "Extra": EMPTY},
    add("Top", "v", "Leaf"), add("Top.Nobody", "v", "Extra")))
# What follows from a refused request on an edge is not a second fault.
case("a refused edge request and a plain pass below it", RefusedAtBuild(RequestRefused()),
     assembly({"Top": _HOLDER, "W": _WRAP, "C": _PLAIN},
              add("Top", "v", "W", q="w"), add("W", "b", "C")))
case("a refused edge request on a piece with a local of that key",
     RefusedAtBuild(RequestRefused()),
     assembly({"Top": _HOLDER, "C": Piece((Write("x", Const(5)), Return(Pass("x"))))},
              add("Top", "v", "C", x="y", q="w")))
case("a refused edge request, then a save", RefusedAtBuild(RequestRefused()),
     Assembly((Register("Top", _HOLDER), Register("H", _PLAIN),
               add("Top", "v", "H", x="y", nokey="w"), Save("Saved")), OUTSIDE, ()))

# A pass is not held to what an import may take.
case("a pass after a request that only a pass carries", Returned(7), assembly(
    {"Top": _ASKED_TOP, "O": Piece((Write("t", Pass("x")), Hole("a"))).bind(x="renamed"),
     "Leaf": OUTER_X},
    add("Top", "v", "O"), add("O", "a", "Leaf"), args=(7,)))

# An address that stops at the name of a saved build inside another. The rule
# gives the saved name only to the outermost build, so no use is there. Astichi
# follows the address and then finds no hole.
case("an address that stops at an inner saved name", RefusedAtBuild(NoSuchUse()),
     Assembly((Register("Core", fn(Import("x"), Import("y"), Hole("a")).bind(x="y", y="x")),
               Save("Saved"), Register("Root", Piece((Hole("b"),))), add("Root", "b", "Saved"),
               Save("Top"), Register("Fill", EMPTY), add("Top.Root.Saved.Core", "a", "Fill"),
               Register("Leaf", OUTER_X), add("Top.Root.Saved", "a", "Leaf")),
              OUTSIDE, ()),
     astichi=RefusedAtBuild(NoSuchHole()), finding=4)


def _thrice(address: str) -> Assembly:
    core = fn(Import("x"), Import("y"), Hole("a")).bind(x="y", y="x")
    return Assembly(
        (Register("Core", core), Save("S1"), Save("S2"), Save("S3"),
         Register("Leaf", OUTER_X), add(address, "a", "Leaf")), OUTSIDE, ())


case("a root saved three times, by the last saved name", Returned(22), _thrice("S3"))
case("a root saved three times, by two saved names", Returned(22), _thrice("S3.S2"))
case("a root saved three times, by three saved names", Returned(22), _thrice("S3.S2.S1"),
     astichi=RefusedAtBuild(NoSuchUse()), finding=4)
case("a root saved three times, by its full address", Returned(22), _thrice("S3.S2.S1.Core"),
     astichi=RefusedAtBuild(NoSuchUse()), finding=4)

# More of finding 1: a private write captures a read it has no part in.
case("a private write at a module-level hole and the function's free read", Returned(23),
     assembly({"Root": Piece((Hole("m"), Function("fn", (), (Return(Read("renamed")),)))),
               "W": _WRITER}, add("Root", "m", "W")),
     astichi=Returned(5), finding=1)
case("an owner's local and a name that a request supplied", Returned(23), assembly(
    {"Top": _HOLDER, "O": Piece((Import("price"), Hole("a"))).bind(price="renamed"),
     "L": Piece((Write("renamed", Const(5)), Hole("b"))),
     "Leaf": Piece((Return(Pass("price", outer=True)),))},
    add("Top", "v", "O"), add("O", "a", "L"), add("L", "b", "Leaf")),
    astichi=Returned(5), finding=1)
# The inserted form of finding 6.
case("an inserted piece's local and its own bound read", Returned(23), assembly(
    {"Top": _HOLDER, "H": Piece((Write("renamed", Const(5)), Return(Pass("k")))).bind(k="renamed")},
    add("Top", "v", "H")), astichi=Returned(5), finding=6)
# Finding 13 for an import: a request further out makes it skip the nearer local.
case("an import under an owner's local, with a request further out", Returned(5), assembly(
    {"Top": _HOLDER, "O": Piece((Import("renamed"), Hole("a"))).bind(renamed="price"),
     "L": Piece((Write("renamed", Const(5)), Hole("b"))), "Leaf": _ASKING_CHILD},
    add("Top", "v", "O"), add("O", "a", "L"), add("L", "b", "Leaf")),
    astichi=Returned(41), finding=13)
# Finding 14 with the function's read before the hole.
case("a shared write behind a piece that did not ask, read first", UnboundLocal("y"), assembly(
    {"Host": fn(Write("t", Read("y")), Hole("a"), Return(Read("t"))), "Wrap": _WRAP,
     "Writer": Piece((Import("y", outer=True), Write("y", Const(5))))},
    add("Host", "a", "Wrap"), add("Wrap", "b", "Writer")),
    astichi=Returned(22), finding=14)

# A child beside the host's own free read of one spelling (X5).
_FREE_READ = fn(Hole("a"), Return(Read("x")))
case("a child's private write beside the host's free read", Returned(11), assembly(
    {"Host": _FREE_READ, "C": Piece((Write("x", Const(8)),))}, add("Host", "a", "C")),
    astichi=Unexpected(NameError), finding=17)
case("a child's private write beside a piece-level name the function reads", Returned(6),
     assembly({"Root": Piece((Write("renamed", Const(6)),
                              Function("fn", (), (Hole("a"), Return(Read("renamed")))))),
               "W": _WRITER}, add("Root", "a", "W")),
     astichi=Unexpected(NameError), finding=17)
case("a child's outer pass beside the host's free read", Returned(11), assembly(
    {"Host": _FREE_READ, "C": OUTER_X}, add("Host", "a", "C")),
    astichi=RefusedAtBuild(ConflictingDemands()), finding=18)
case("a bound pass beside a piece-level outer import", Returned((22, 22)), assembly(
    {"P": Piece((Import("y", outer=True),
                 Function("fn", (), (Return((Pass("x"), Read("y"))),)))).bind(x="y")}),
    astichi=Unexpected(NameError), finding=19)

# -- what the first version declines to answer --------------------------------
# The evaluator raises ``OutsideScope`` for each of these. It gives no outcome,
# so nothing is compared. Each needs a rule and a witness before it is lifted.

NOT_MODELLED: dict[str, Assembly] = {
    # A site with no request beside the piece's own name of that spelling. F0
    # consults nothing inside the piece. Python would read the piece's own name.
    "an inserted piece's own outer pass beside its local": assembly(
        {"Top": _HOLDER, "H": Piece((Write("x", Const(5)), Return(Pass("x", outer=True))))},
        add("Top", "v", "H")),
    "a root's own outer pass beside its parameter": assembly(
        {"P": fn(Return(Pass("x", outer=True)), params=("x",))}, args=(7,)),
    "a root's own outer import beside its parameter": assembly(
        {"P": fn(Import("x", outer=True), Return(Read("x")), params=("x",))}, args=(7,)),
    "a root's own outer pass beside its local": assembly(
        {"P": fn(Write("x", Const(5)), Return(Pass("x", outer=True)))}),
    # A hole inside a default suite. The Python engine refuses to target it. The
    # native engine refuses while the default is kept, and once it is replaced it
    # builds and drops the contribution.
    "an edge into a hole inside a kept default": assembly(
        {"P": fn(default("a", Write("w", Const(1)), Hole("b")), Return(Const(0))),
         "Leaf": Piece((Return(Const(1)),))},
        add("P", "b", "Leaf")),
    "an edge into a hole inside a replaced default": assembly(
        {"P": fn(default("a", Write("w", Const(1)), Hole("b")), Return(Const(0))),
         "Leaf": Piece((Return(Const(1)),)), "Empty": EMPTY},
        add("P", "b", "Leaf"), add("P", "a", "Empty")),
    "a request on the edge that inserts a saved build": assembly(
        {"Mid": Piece((Hole("m"),)), "R": _PLAIN}, add("Mid", "m", "R"), Save("S"),
        Register("Top", _HOLDER), add("Top", "v", "S", x="y")),
    # The Python engine refuses this source and the native engine accepts it.
    "one key both imported and passed": assembly(
        {"P": fn(Import("x", outer=True), Return(Pass("x", outer=True)))}),
    "two holes of one name in one suite": assembly(
        {"P": fn(Hole("a"), Hole("a")), "Leaf": Piece((Return(Const(1)),))},
        add("P", "a", "Leaf")),
    "three levels of function": assembly(
        {"P": fn(Function("g", (), (Function("h", (), (Return(Const(1)),)),)), Return(Const(0)))}),
    "a free read in an inserted piece": assembly(
        {"Top": _HOLDER, "Leaf": Piece((Return(Read("x")),))}, add("Top", "v", "Leaf")),
    "a module-level name read before it is written": assembly(
        {"P": Piece((If(Const(False), (Write("x", Const(5)),)),
                     Function("fn", (), (Return(Read("x")),))))}),
    # Whether a request renews what an import may take. Astichi says no.
    "an import behind a piece that did not ask, then a request": assembly(
        {"Top": _ASKED_TOP, "O": _RENAMING_OWNER, "W": _WRAP, "Leaf": _IMPORT_X},
        add("Top", "v", "O"), add("O", "a", "W"), add("W", "b", "Leaf"), args=(7,)),
    "an import after a request that only a pass carries": assembly(
        {"Top": _ASKED_TOP, "O": Piece((Write("t", Pass("x")), Hole("a"))).bind(x="renamed"),
         "Leaf": _IMPORT_X},
        add("Top", "v", "O"), add("O", "a", "Leaf"), args=(7,)),
    # Astichi's request on an edge does not reach a site inside a default suite.
    "an edge request for a site inside a kept default": assembly(
        {"Top": _HOLDER, "H": Piece((default("load", Write("t", Pass("x"))), Hole("a"))),
         "Leaf": OUTER_X},
        add("Top", "v", "H", x="y"), add("H", "a", "Leaf")),
    "an edge request for a site inside a replaced default": assembly(
        {"Top": _HOLDER, "H": Piece((default("load", Write("t", Pass("x"))), Hole("a"))),
         "Empty": EMPTY, "Leaf": OUTER_X},
        add("Top", "v", "H", x="y"), add("H", "load", "Empty"), add("H", "a", "Leaf")),
    # No rule says which of two faults of different kinds is reported.
    "an untouched plain pass and an unfilled hole": assembly(
        {"Top": fn(Hole("v"), Hole("w")), "H": _PLAIN}, add("Top", "v", "H")),
    "a refused edge request, then an edge into a missing hole": assembly(
        {"Top": _HOLDER, "H": OUTER_X, "Extra": EMPTY},
        add("Top", "v", "H", nokey="y"), add("Top", "nowhere", "Extra")),
    "an edge into a missing hole, then a refused edge request": assembly(
        {"Top": _HOLDER, "H": OUTER_X, "Extra": EMPTY},
        add("Top", "nowhere", "Extra"), add("Top", "v", "H", nokey="y")),
    "an edge into a missing hole and an unfilled hole": assembly(
        {"Top": _HOLDER, "Leaf": OUTER_X}, add("Top", "nowhere", "Leaf")),
    # More than one edge at fault or reaching no use. Astichi reports the one
    # that was added first, and one edge's fault can leave another unreached.
    "an edge into an instance whose own edge is at fault": assembly(
        {"Top": _HOLDER, "Leaf": OUTER_X, "Mid": _WRAP, "Extra": EMPTY},
        add("Top", "v", "Leaf"), add("Top", "nowhere", "Mid"), add("Mid", "b", "Extra")),
    "a refused request on an edge into an instance whose own edge is at fault": assembly(
        {"Top": _HOLDER, "Leaf": OUTER_X, "Mid": _WRAP, "H": _BOUND},
        add("Top", "v", "Leaf"), add("Mid", "b", "H", x="z"), add("Top", "nowhere", "Mid")),
    "a bad address into an instance that one edge places and another misplaces": assembly(
        {"Top": _HOLDER, "Mid": _WRAP, "Extra": OUTER_X, "K": EMPTY},
        add("Top", "v", "Mid"), add("Mid.Nobody", "b", "K"),
        add("Top", "nowhere", "Mid"), add("Mid", "b", "Extra")),
    "two instances that only reach one another": assembly(
        {"Top": _HOLDER, "Leaf": OUTER_X, "P": _WRAP, "Q": _WRAP},
        add("Top", "v", "Leaf"), add("P", "b", "Q"), add("Q", "b", "P")),
    "two instances that only reach one another, beside a bad address": assembly(
        {"Top": _HOLDER, "Leaf": OUTER_X, "P": _WRAP, "Q": _WRAP, "K": EMPTY},
        add("Top", "v", "Leaf"), add("P", "b", "Q"), add("Q", "b", "P"),
        add("Top.Nobody", "v", "K")),
    # Its source is never placed, so nothing checks the request it carries.
    "an edge into a missing hole that also carries a request": assembly(
        {"Top": _HOLDER, "Leaf": OUTER_X, "H": _PLAIN},
        add("Top", "v", "Leaf"), add("Top", "nowhere", "H", q="w")),
    # The hole stays unfilled only because the edge into it names no instance.
    "an edge from an unregistered instance into the only hole": Assembly(
        (Register("Top", _HOLDER), Add(("Top",), "v", "Ghost")), OUTSIDE, ()),
    # A request that would be settled, after one that is not.
    "an import after two requests, the first behind a piece that did not ask": assembly(
        {"Top": _ASKED_TOP, "Outer": Piece((Import("m"), Hole("a"))).bind(m="renamed"),
         "Inner": Piece((Import("x"), Hole("a"))).bind(x="m"), "W": _WRAP, "Leaf": _IMPORT_X},
        add("Top", "v", "Outer"), add("Outer", "a", "Inner"), add("Inner", "a", "W"),
        add("W", "b", "Leaf"), args=(7,)),
    "an instance inserted into itself": Assembly(
        (Register("Top", _HOLDER), Register("Leaf", Piece((Hole("a"),))),
         add("Top", "v", "Leaf"), add("Leaf", "a", "Leaf")), OUTSIDE, ()),
    "two roots": assembly({"A": fn(Return(Const(1))), "B": EMPTY}),
    "an argument too few": assembly({"P": fn(Return(Const(1)), params=("x",))}),
}

"""A discarded branch cannot lend its identifier binding to another insertion."""

import ast

import pytest

import astichi


def host(*, extra: str = ""):
    return astichi.compile(
        "def record(cost):\n"
        + extra
        + "    with astichi_hole(load) as astichi_fallback:\n"
        "        temp = astichi_pass(cost)\n"
        "    astichi_hole(read)"
    ).bind_identifier(cost="price")


def assemble(parent, *, reader: str, late: bool = False):
    b = astichi.build()
    b.add.Host(parent)
    b.add.Read(astichi.compile(reader))
    b.Host.read.add.Read()
    if late:
        saved = b.build()
        b = astichi.build()
        b.add.Saved(saved)
        target = b.Saved.Host
    else:
        target = b.Host
    b.add.Replace(astichi.compile("temp = 0"))
    target.load.add.Replace()
    return b.build()


def outcome(piece) -> int:
    ns = {"price": 41}
    exec(compile(piece.to_executable_ast(), "<record>", "exec"), ns)
    return ns["record"](7)


@pytest.mark.parametrize("late", [False, True])
@pytest.mark.parametrize("reader", [
    "return astichi_pass(cost, outer_bind=True)",
    "astichi_import(cost, outer_bind=True)\nreturn cost",
])
def test_discarded_source_cannot_forward(late: bool, reader: str) -> None:
    for extra, expected in [("", 7), ("    retained = astichi_pass(cost)\n", 41)]:
        piece = assemble(host(extra=extra), reader=reader, late=late)
        assert outcome(piece) == expected
        restored = astichi.compile(piece.emit(), source_kind="astichi-emitted")
        assert outcome(restored) == expected
        assert ast.dump(piece.to_executable_ast()) == ast.dump(restored.to_executable_ast())


@pytest.mark.parametrize(("outer", "expected"), [("cost", 41), ("alias", 7)])
def test_replacing_a_saved_supplier_resumes_outer_lookup(outer: str, expected: int) -> None:
    def build(staged: bool):
        b = astichi.build()
        b.add.Top(astichi.compile(
            f"def record(cost):\n value = astichi_pass({outer})\n astichi_hole(body)"
        ).bind_identifier({outer: "price"}))
        b.add.Middle(astichi.compile(
            "with astichi_hole(load) as astichi_fallback:\n"
            " temp = astichi_pass(cost)\nastichi_hole(reader)"
        ).bind_identifier(cost="alias"))
        b.Top.body.add.Middle()
        b.add.Read(astichi.compile("return astichi_pass(cost, outer_bind=True)"))
        b.Middle.reader.add.Read()
        if staged:
            saved = b.build()
            b = astichi.build()
            b.add.Saved(saved)
        b.add.Replace(astichi.compile("pass"))
        (b.Saved.Top.Middle if staged else b.Middle).load.add.Replace()
        return b.build()

    early, late = build(False), build(True)
    assert ast.dump(early.to_executable_ast()) == ast.dump(late.to_executable_ast())
    assert outcome(late) == expected


@pytest.mark.parametrize("source", [
    "def cost__astichi_arg__(): pass",
    "func(cost__astichi_arg__=0)",
    "import cost__astichi_arg__",
    "temp = cost__astichi_arg__",
])
def test_discarded_identifier_slot_cannot_forward(source: str) -> None:
    parent = astichi.compile(
        "def record(cost):\n"
        "    with astichi_hole(load) as astichi_fallback:\n"
        f"        {source}\n"
        "    astichi_hole(read)"
    ).bind_identifier(cost="price")
    piece = assemble(parent, reader="return astichi_pass(cost, outer_bind=True)", late=True)
    assert outcome(piece) == 7


def layer():
    """The default holds this layer's only request to read price for cost."""
    return astichi.compile(
        "with astichi_hole(load) as astichi_fallback:\n"
        "    temp = astichi_pass(cost)\n"
        "astichi_hole(inner)"
    ).bind_identifier(cost="price")


def nest(*, cut: str, reuse: bool, replace: str):
    """A encloses B and the reader sits in B. Return the builder, not the result."""
    outer = layer()
    b = astichi.build()
    b.add.Top(astichi.compile("def record(cost):\n astichi_hole(top)"))
    b.add.A(outer)
    b.add.B(outer if reuse else layer())
    b.Top.top.add.A()
    b.A.inner.add.B()

    def read(owner) -> None:
        b.add.Read(astichi.compile("return astichi_pass(cost, outer_bind=True)"))
        owner.inner.add.Read()

    if cut != "before":
        read(b.B)
    a, inner = b.A, b.B
    if cut != "none":
        saved = b.build()
        b = astichi.build()
        b.add.Saved(saved)
        a = b.Saved.Top.A
        inner = a.B
        if cut == "before":
            read(inner)
    if "A" in replace:
        b.add.ReplaceA(astichi.compile("pass"))
        a.load.add.ReplaceA()
    if "B" in replace:
        b.add.ReplaceB(astichi.compile("pass"))
        inner.load.add.ReplaceB()
    return b


@pytest.mark.parametrize("cut", ["none", "before", "after"])
@pytest.mark.parametrize("replace", ["", "A", "B", "AB"])
def test_reused_layer_keeps_each_enclosing_supplier(cut: str, replace: str) -> None:
    # One bound object used at two nested positions is two physical owners.
    # Losing the inner declaration must resume at the outer one.
    expected = 7 if replace == "AB" else 41
    shared = nest(cut=cut, reuse=True, replace=replace).build()
    separate = nest(cut=cut, reuse=False, replace=replace).build()
    assert outcome(separate) == expected
    assert outcome(shared) == expected
    assert ast.dump(shared.to_executable_ast()) == ast.dump(separate.to_executable_ast())


@pytest.mark.parametrize("save", [False, True])
@pytest.mark.parametrize("reuse", [False, True])
def test_reused_swap_applies_once_per_use(save: bool, reuse: bool) -> None:
    def swap():
        return astichi.compile(
            "astichi_import(x)\nastichi_import(y)\nastichi_hole(a)"
        ).bind_identifier(x="y", y="x")

    first = swap()
    b = astichi.build()
    b.add.Root(astichi.compile("def record():\n astichi_hole(top)"))
    b.add.A(first)
    b.Root.top.add.A()
    b.add.B(first if reuse else swap())
    b.A.a.add.B()
    target = b.B.a
    if save:
        saved = b.build()
        b = astichi.build()
        b.add.Saved(saved)
        target = b.Saved.Root.A.B.a
    b.add.Leaf(astichi.compile("return astichi_pass(x, outer_bind=True)"))
    target.add.Leaf()
    ns = {"x": 11, "y": 22}
    exec(compile(b.build().to_executable_ast(), "<record>", "exec"), ns)
    assert ns["record"]() == 11  # two exchanges restore the original


# The same import of x, declared four ways inside one default suite.
IMPORTS = {
    "direct": "        astichi_import(x)\n        seen.append(x)\n",
    "conditional": "        if True:\n            astichi_import(x)\n            seen.append(x)\n",
    "function": (
        "        def inner():\n            astichi_import(x)\n            return x\n"
        "        seen.append(inner())\n"
    ),
    "class": (
        "        class Inner:\n            astichi_import(x)\n            held = x\n"
        "        seen.append(Inner.held)\n"
    ),
}


def importing(placement: str, *, tail: str, replaced: bool, late: bool = False):
    b = astichi.build()
    b.add.Host(astichi.compile(
        "def record(x):\n    with astichi_hole(load) as astichi_fallback:\n"
        + IMPORTS[placement] + tail
    ).bind_identifier(x="y"))
    if "astichi_hole(read)" in tail:
        b.add.Read(astichi.compile("return astichi_pass(x, outer_bind=True)"))
        b.Host.read.add.Read()
    target = b.Host
    if late:
        saved = b.build()
        b = astichi.build()
        b.add.Saved(saved)
        target = b.Saved.Host
    if replaced:
        b.add.Replace(astichi.compile("pass"))
        target.load.add.Replace()
    return b.build()


def run(piece) -> tuple[int, list[int]]:
    seen: list[int] = []
    ns = {"y": 22, "seen": seen}
    exec(compile(piece.to_executable_ast(), "<record>", "exec"), ns)
    return ns["record"](x=11), seen  # the keyword also checks the signature


@pytest.mark.parametrize("placement", list(IMPORTS))
@pytest.mark.parametrize("replaced", [False, True])
def test_fallback_import_stays_inside_its_suite(placement: str, replaced: bool) -> None:
    # A declaration in a default belongs to that suite, wherever it sits
    # inside. It may not rename the enclosing function's own reads.
    piece = importing(placement, tail="    return x", replaced=replaced)
    expected = (11, [] if replaced else [22])
    assert run(piece) == expected
    restored = astichi.compile(piece.emit(), source_kind="astichi-emitted")
    assert run(restored) == expected
    assert ast.dump(piece.to_executable_ast()) == ast.dump(restored.to_executable_ast())


@pytest.mark.parametrize("placement", list(IMPORTS))
@pytest.mark.parametrize(("replaced", "late"), [(False, False), (True, False), (True, True)])
def test_fallback_import_supplies_only_while_selected(
    placement: str, replaced: bool, late: bool
) -> None:
    piece = importing(placement, tail="    astichi_hole(read)", replaced=replaced, late=late)
    expected = (11, []) if replaced else (22, [22])
    assert run(piece) == expected
    restored = astichi.compile(piece.emit(), source_kind="astichi-emitted")
    assert run(restored) == expected

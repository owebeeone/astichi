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

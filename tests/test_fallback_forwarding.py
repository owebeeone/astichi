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

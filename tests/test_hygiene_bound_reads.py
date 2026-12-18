"""A private write in one inserted piece may not capture another piece's bound read."""

import pytest

import astichi

READERS = {
    "pass": "return astichi_pass(x)",
    "import": "astichi_import(x)\nreturn x",
}
OUTER_READERS = {
    "pass": "return astichi_pass(x, outer_bind=True)",
    "import": "astichi_import(x, outer_bind=True)\nreturn x",
}


def run(piece) -> object:
    ns = {"x": 11, "y": 22, "renamed": 22}
    exec(compile(piece.to_executable_ast(), "<fn>", "exec"), ns)
    return ns["fn"]()


def reloaded(piece):
    return astichi.compile(piece.emit(), source_kind="astichi-emitted")


@pytest.mark.parametrize("reader", list(READERS))
@pytest.mark.parametrize("writer_first", [True, False])
@pytest.mark.parametrize("host", ["def fn():\n astichi_hole(a)", "astichi_hole(a)"])
def test_sibling_private_writer_cannot_capture_a_bound_read(
    reader: str, writer_first: bool, host: str
) -> None:
    def assemble(writer: str):
        b = astichi.build()
        if host.startswith("def"):
            b.add.Host(astichi.compile(host))
            target = b.Host
        else:
            # The same pair directly in a piece that a function encloses.
            b.add.Top(astichi.compile("def fn():\n astichi_hole(top)"))
            b.add.Host(astichi.compile(host))
            b.Top.top.add.Host()
            target = b.Host
        b.add.Writer(astichi.compile(writer))
        b.add.Reader(astichi.compile(READERS[reader]).bind_identifier(x="renamed"))
        target.a.add.Writer(order=0 if writer_first else 1)
        target.a.add.Reader(order=1 if writer_first else 0)
        return b.build()

    private = assemble("renamed = 5")
    assert run(private) == 22
    assert run(reloaded(private)) == 22
    if host.startswith("def") and writer_first:
        # Only an explicit import shares the binding with the reader. A shared
        # write after the read would make the name an unassigned local.
        shared = assemble("astichi_import(renamed, outer_bind=True)\nrenamed = 5")
        assert run(shared) == 5


@pytest.mark.parametrize("reader", list(OUTER_READERS))
@pytest.mark.parametrize("writer_first", [True, False])
@pytest.mark.parametrize("reload_saved", [False, True])
def test_private_writer_beside_a_forwarded_reader_at_a_saved_hole(
    reader: str, writer_first: bool, reload_saved: bool
) -> None:
    first = astichi.build()
    first.add.Host(astichi.compile("def fn():\n astichi_hole(a)"))
    first.add.Child(astichi.compile("astichi_import(x)\nastichi_hole(b)").bind_identifier(x="y"))
    first.Host.a.add.Child()
    second = astichi.build()
    second.add.Saved(first.build())
    second.add.Writer(astichi.compile("y = 5"))
    second.add.Leaf(astichi.compile(OUTER_READERS[reader]))
    second.Saved.Host.Child.b.add.Writer(order=0 if writer_first else 1)
    second.Saved.Host.Child.b.add.Leaf(order=1 if writer_first else 0)
    piece = second.build()
    if reload_saved:
        piece = reloaded(piece)
    assert run(piece) == 22


def test_function_parameter_still_wins_over_a_private_sibling_writer() -> None:
    b = astichi.build()
    b.add.Host(astichi.compile("def fn(renamed=7):\n astichi_hole(a)"))
    b.add.Writer(astichi.compile("renamed = 5"))
    b.add.Reader(astichi.compile(READERS["pass"]).bind_identifier(x="renamed"))
    b.Host.a.add.Writer(order=0)
    b.Host.a.add.Reader(order=1)
    assert run(b.build()) == 7

"""Lifecycle and provenance checks for the optional composition consumer."""

import ast

import pytest

import astichi
from astichi.observation import Composition, IdentifierBatch, Rename


class Recorder:
    def __init__(self) -> None:
        self.batches: list[IdentifierBatch] = []
        self.layout: Composition | None = None
        self.decisions: tuple[Rename, ...] | None = None

    def bind_identifiers(self, batch: IdentifierBatch) -> None:
        assert self.layout is None
        assert batch.operation == len(self.batches)
        self.batches.append(batch)
        batch.template.body.clear()

    def compose(self, composition: Composition) -> None:
        assert self.layout is None
        self.layout = composition
        composition.template.body.clear()

    def rename(self, decisions: tuple[Rename, ...]) -> None:
        assert self.layout is not None
        assert self.decisions is None
        self.decisions = decisions

    def finish(self, executable: ast.Module) -> str:
        assert self.decisions is not None
        answer = ast.unparse(executable)
        executable.body.clear()
        return answer


def test_immediate_atomic_binding_is_private_to_one_observation() -> None:
    source = astichi.compile("return astichi_pass(x), astichi_pass(y)")
    for left, right in (("y", "x"), ("first", "last")):
        record = Recorder()
        with astichi.observe(record) as run:
            bound = source.bind_identifier(x=left, y=right)
            (batch,) = record.batches
            assert [(s.source_name, s.emitted_name) for s in batch.substitutions] == [
                ("x", left),
                ("y", right),
            ]
            assert run.finish(bound) == f"return ({left}, {right})"
            with pytest.raises(ValueError, match="closed"):
                run.finish(bound)
        assert ast.unparse(bound.to_executable_ast()) == f"return ({left}, {right})"
        assert record.layout is not None and record.decisions is not None
        expected = tuple(s.origin for s in batch.substitutions)
        assert tuple(item.origin for item in record.layout.inputs) == expected
        assert tuple(item.origin for item in record.decisions) == expected
        assert len(set(expected)) == 2


def test_parent_rebind_is_an_explicit_derivation() -> None:
    record = Recorder()
    with astichi.observe(record) as run:
        b = astichi.build()
        b.add.Parent(astichi.compile("astichi_import(x)\nastichi_hole(a)", arg_names={"x": "key"}))
        b.add.Child(astichi.compile("return astichi_pass(y)").bind_identifier(y="x"))
        b.Parent.a.add.Child()
        piece = b.build()
        parent, child, forwarded = record.batches
        assert forwarded.substitutions[0].predecessor == child.substitutions[0].origin
        assert forwarded.substitutions[0].emitted_name == parent.substitutions[0].emitted_name
        assert run.finish(piece) == "return key"
    assert record.layout is not None
    assert record.layout.inputs[0].origin == forwarded.substitutions[0].origin
    assert not any(hasattr(n, "_astichi_origin") for n in ast.walk(piece.tree))


def test_prebound_input_and_cancelled_observation_cannot_publish() -> None:
    piece = astichi.compile("return astichi_pass(x)").bind_identifier(x="key")
    with astichi.observe(Recorder()) as run:
        with pytest.raises(ValueError, match="before binding"):
            run.finish(piece)
    with astichi.observe(Recorder()) as cancelled:
        pass
    with pytest.raises(ValueError, match="closed"):
        cancelled.finish(piece)


def test_failed_consumer_does_not_poison_the_next_build() -> None:
    class Refuse(Recorder):
        def bind_identifiers(self, batch: IdentifierBatch) -> None:
            raise RuntimeError("refused")

    source = astichi.compile("return astichi_pass(x)")
    with astichi.observe(Refuse()) as broken:
        with pytest.raises(RuntimeError, match="refused"):
            source.bind_identifier(x="key")
        with pytest.raises(ValueError, match="closed"):
            broken.finish(source)
    with astichi.observe(Recorder()) as fresh:
        assert fresh.finish(source.bind_identifier(x="key")) == "return key"


def test_partial_coverage_of_a_binding_batch_fails_closed() -> None:
    source = astichi.compile("def f__astichi_arg__(): return astichi_pass(x)")
    with astichi.observe(Recorder()) as run:
        with pytest.raises(ValueError, match="outside a name"):
            source.bind_identifier(f="fn", x="key")
        with pytest.raises(ValueError, match="closed"):
            run.finish(source)


def test_observer_detects_reapplication_before_hygiene(monkeypatch: pytest.MonkeyPatch) -> None:
    from astichi.materialize import api

    record = Recorder()
    with astichi.observe(record) as run:
        bound = astichi.compile("return astichi_pass(x), astichi_pass(y)").bind_identifier(
            x="y", y="x"
        )
        # Deliberately restore the old materializer's second substitution.
        original = api._normalize_defaulted_block_holes

        def replay(tree: ast.Module) -> None:
            original(tree)
            api._BoundaryPassRenamer({"x": "y", "y": "x"}).visit(tree)

        monkeypatch.setattr(api, "_normalize_defaulted_block_holes", replay)
        with pytest.raises(ValueError, match="unexpected identifier substitution"):
            run.finish(bound)
        assert record.layout is None
        assert record.decisions is None


@pytest.mark.parametrize("name", ["x", "other"])
def test_selected_occurrences_are_independent_of_the_destination(name: str) -> None:
    record = Recorder()
    with astichi.observe(record) as session:
        child = astichi.compile(
            "def other(x): return x\nresult = (x__astichi_arg__, x, astichi_pass(x))"
        ).bind_identifier(x=name)
        builder = astichi.build()
        builder.add.Host(astichi.compile("astichi_hole(a)"))
        builder.add.Child(child)
        for order in (1, 2):
            builder.Host.a.add.Child(order=order)
        session.finish(builder.build())
    (batch,) = record.batches
    assert batch.requests == (("x", name),)
    assert [entry.source_name for entry in batch.substitutions] == ["x__astichi_arg__", "x"]
    assert record.layout is not None
    assert [entry.origin for entry in record.layout.inputs if entry.origin] == [
        s.origin for s in batch.substitutions
    ] * 2


@pytest.mark.parametrize("mapping", [(), ({},)])
def test_empty_external_binding_preserves_overlap_detection(mapping: tuple) -> None:
    source = astichi.compile("return astichi_pass(x), astichi_pass(y)")
    with astichi.observe(Recorder()):
        first = source.bind_identifier(x="y").bind(*mapping)
        with pytest.raises(ValueError, match="ambiguous sequential"):
            first.bind_identifier(y="x")


def test_immutable_copies_do_not_drop_the_plan() -> None:
    record = Recorder()
    with astichi.observe(record) as session:
        initial = astichi.compile("return astichi_pass(x)").bind_identifier(x="key")
        clone = initial.bind({}).with_keep_names({"key"}).bind()
        assert session.finish(clone) == "return key"
    assert record.layout is not None
    assert record.layout.inputs[0].origin == record.batches[0].substitutions[0].origin


def test_ordinary_materialization_does_not_launder_a_prebound_input() -> None:
    with astichi.observe(Recorder()) as run:
        bound = astichi.compile("return astichi_pass(x)").bind_identifier(x="key")
        result = bound.materialize()
        with pytest.raises(ValueError, match="erased binding history"):
            run.finish(result)
    with astichi.observe(Recorder()) as fresh:
        with pytest.raises(ValueError, match="erased binding history"):
            fresh.finish(result.bind())
    with astichi.observe(Recorder()) as fresh:
        assert fresh.finish(astichi.compile("return key")) == "return key"


def test_recursive_finish_cannot_publish_another_result() -> None:
    class Consumer(Recorder):
        def compose(self, composition: Composition) -> None:
            with pytest.raises(ValueError, match="already in progress"):
                run.finish(other)
            super().compose(composition)

    other = astichi.compile("return 2")
    with astichi.observe(Consumer()) as run:
        assert run.finish(astichi.compile("return 1")) == "return 1"
    with astichi.observe(Recorder()) as fresh:
        assert fresh.finish(other) == "return 2"


def test_selected_block_may_not_silently_lose_its_links(monkeypatch: pytest.MonkeyPatch) -> None:
    from astichi.materialize import api

    original = api._replace_targets_in_tree

    def drop_link(tree, **kwargs):
        original(tree, **kwargs)
        for call in ast.walk(tree):
            if isinstance(call, ast.Call) and getattr(call.func, "id", None) == "astichi_pass":
                call.args[0] = ast.copy_location(ast.Name(id="other", ctx=ast.Load()), call.args[0])

    monkeypatch.setattr(api, "_replace_targets_in_tree", drop_link)
    with astichi.observe(Recorder()):
        builder = astichi.build()
        builder.add.Host(astichi.compile("def fn(): astichi_hole(a)"))
        builder.add.Child(astichi.compile("return astichi_pass(x)").bind_identifier(x="y"))
        builder.Host.a.add.Child()
        with pytest.raises(ValueError, match="lost binding identity"):
            builder.build()


def test_external_statement_removal_reindexes_real_occurrences() -> None:
    record = Recorder()
    with astichi.observe(record) as run:
        source = astichi.compile("astichi_bind_external(n)\nreturn n, x__astichi_arg__, key")
        bound = source.bind_identifier(x="key").bind(n=2)
        assert run.finish(bound) == "return (2, key, key)"
    assert record.layout is not None
    assert [entry.origin for entry in record.layout.inputs] == [
        record.batches[0].substitutions[0].origin,
        None,
    ]


def test_unbound_sibling_stays_unbound_on_emission() -> None:
    builder = astichi.build()
    builder.add.Read(astichi.compile("return slot__astichi_arg__"))
    builder.add.Write(astichi.compile("slot__astichi_arg__=9").bind_identifier(slot="bound"))
    built = builder.build()
    text = built.emit(provenance=False)
    assert "return slot__astichi_arg__" in text
    with pytest.raises(ValueError, match="ambiguous binding"):
        built.bind_identifier(slot="bound")
    for piece in (built, astichi.compile(text, source_kind="astichi-emitted")):
        with pytest.raises(ValueError, match="unresolved identifier"):
            piece.to_executable_ast()


def test_insertion_identity_survives_nested_reuse_and_one_late_replacement() -> None:
    class Branches(Recorder):
        def __init__(self):
            super().__init__()
            self.insertions = []
            self.fallbacks = []

        def insert(self, event):
            self.insertions.append(event)

        def select_fallback(self, event):
            self.fallbacks.append(event)

    observer = Branches()
    with astichi.observe(observer) as session:
        original = astichi.build()
        original.add.Host(astichi.compile(
            "with astichi_hole(load) as astichi_fallback:\n"
            " temp = astichi_pass(cost)\nastichi_hole(reader)"
        ).bind_identifier(cost="price"))
        original.add.Read(astichi.compile("return astichi_pass(cost, outer_bind=True)"))
        original.Host.reader.add.Read()
        saved = original.build().bind({})
        pair = astichi.build()
        pair.add.Left(saved)
        pair.add.Right(saved)
        pair.add.Replace(astichi.compile("pass"))
        pair.Left.Host.load.add.Replace()
        wrap = astichi.build()
        wrap.add.Container(pair.build())
        piece = wrap.build()
        session.finish(piece)

    layout = observer.layout
    assert layout is not None and observer.decisions is not None
    assert tuple(observer.insertions) == layout.insertions
    assert tuple(observer.fallbacks) == layout.fallbacks
    left, right = layout.fallbacks
    assert not left.selected and left.replacements
    assert right.selected and not right.replacements
    assert left.insertion != right.insertion
    assert left.insertion[-1] == right.insertion[-1]  # the original Host
    assert left.insertion[0] == right.insertion[0]  # the enclosing Container
    readers = [i for i in layout.inputs if i.forwarding]
    assert [i.name for i in readers] == ["cost", "price"]
    assert readers[0].forwarding[0].origin == readers[1].forwarding[0].origin
    assert [i.forwarding[0].applied for i in readers] == [False, True]
    assert [i.forwarding[0].owner for i in readers] == [s.owner for s in layout.supplies]
    assert [i.insertion for i in layout.inputs] == [d.insertion for d in observer.decisions]
    assert [i.forwarding for i in layout.inputs] == [d.forwarding for d in observer.decisions]
    assert all(not hasattr(n, "_astichi_insertion") for n in ast.walk(piece.tree))


def test_fallback_callback_failure_closes_the_session() -> None:
    class Refuse(Recorder):
        def select_fallback(self, event):
            raise RuntimeError("refuse selection")

    with astichi.observe(Refuse()) as session:
        piece = astichi.compile("with astichi_hole(a) as astichi_fallback:\n pass")
        with pytest.raises(RuntimeError, match="refuse selection"):
            session.finish(piece)
        with pytest.raises(ValueError, match="closed"):
            session.finish(piece)


@pytest.mark.parametrize("replace", [False, True])
def test_identity_forwarding_depends_on_all_enclosing_defaults(replace: bool) -> None:
    observer = Recorder()
    with astichi.observe(observer) as session:
        b = astichi.build()
        b.add.Host(astichi.compile(
            "with astichi_hole(a) as astichi_fallback:\n"
            " with astichi_hole(b) as astichi_fallback:\n"
            "  temp = astichi_pass(x)\n"
            "astichi_hole(reader)"
        ).bind_identifier(x="x"))
        b.add.Read(astichi.compile("return astichi_pass(x, outer_bind=True)"))
        b.Host.reader.add.Read()
        if replace:
            b.add.Replace(astichi.compile("pass"))
            b.Host.a.add.Replace()
        piece = b.build()
        assert session.finish(piece) == ast.unparse(piece.to_executable_ast())

    layout = observer.layout
    assert layout is not None
    outer, inner = layout.fallbacks
    assert outer.selected == inner.selected == (not replace)
    assert inner.parents == (outer.site,) and not inner.replacements
    (reader,) = [entry for entry in layout.inputs if entry.forwarding]
    assert reader.name == "x"
    assert reader.forwarding[0].applied == (not replace)
    assert (reader.origin is None) == replace


@pytest.mark.parametrize("staged", [False, True])
def test_reused_layer_reports_each_physical_owner_once(staged: bool) -> None:
    observer = Recorder()
    with astichi.observe(observer) as session:
        layer = astichi.compile(
            "with astichi_hole(load) as astichi_fallback:\n"
            " temp = astichi_pass(cost)\nastichi_hole(inner)"
        ).bind_identifier(cost="price")
        b = astichi.build()
        b.add.Top(astichi.compile("def record(cost):\n astichi_hole(top)"))
        b.add.A(layer)
        b.add.B(layer)
        b.Top.top.add.A()
        b.A.inner.add.B()
        b.add.Read(astichi.compile("return astichi_pass(cost, outer_bind=True)"))
        b.B.inner.add.Read()
        inner = b.B
        if staged:
            saved = b.build()
            b = astichi.build()
            b.add.Saved(saved)
            inner = b.Saved.Top.A.B
        b.add.Replace(astichi.compile("pass"))
        inner.load.add.Replace()
        piece = b.build()
        assert session.finish(piece) == ast.unparse(piece.to_executable_ast())

    layout = observer.layout
    assert layout is not None
    (reader,) = [entry for entry in layout.inputs if entry.forwarding]
    assert reader.name == "price"
    declined, applied = reader.forwarding
    assert (declined.applied, applied.applied) == (False, True)
    # The inner use declines first. Its enclosing use of the same request applies.
    assert len(applied.owner) < len(declined.owner)
    assert declined.owner[: len(applied.owner)] == applied.owner
    assert reader.insertion[: len(declined.owner)] == declined.owner
    assert {site.owner for site in layout.supplies} == {declined.owner, applied.owner}
    assert len({site.origin for site in layout.supplies}) == 1  # one bound template

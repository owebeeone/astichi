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
        original = api._resolve_boundary_passes

        def replay(tree: ast.AST, names: dict[str, str], *, pending_only: bool) -> None:
            assert pending_only
            original(tree, names)

        monkeypatch.setattr(api, "_resolve_boundary_passes", replay)
        with pytest.raises(ValueError, match="unexpected identifier substitution"):
            run.finish(bound)
        assert record.layout is None
        assert record.decisions is None

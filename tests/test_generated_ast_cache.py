from __future__ import annotations

from dataclasses import replace

import pytest

import astichi
from astichi.cache import GeneratedAstCache


def _builder(source: str = "answer = 42\n"):
    builder = astichi.build()
    builder.add.Root(astichi.compile(source, file_name="tests/cache_case.py"))
    return builder


def _exec_tree(tree) -> dict[str, object]:
    namespace: dict[str, object] = {}
    exec(compile(tree, "<cached-ast>", "exec"), namespace)  # noqa: S102
    return namespace


def test_builder_executable_ast_cache_hit_skips_build_merge(
    tmp_path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cache = GeneratedAstCache(tmp_path)
    builder = _builder()

    cold_tree = builder.to_executable_ast(cache=cache)
    assert _exec_tree(cold_tree)["answer"] == 42

    import astichi.materialize as materialize_module

    def fail_build_merge(*args: object, **kwargs: object) -> None:
        del args, kwargs
        raise AssertionError("build_merge should not run on a cache hit")

    monkeypatch.setattr(materialize_module, "build_merge", fail_build_merge)

    warm_tree = builder.to_executable_ast(cache=cache)
    assert _exec_tree(warm_tree)["answer"] == 42


def test_builder_executable_ast_cache_hits_from_disk(tmp_path) -> None:
    cache = GeneratedAstCache(tmp_path)
    builder = _builder()
    key = cache.key_for_builder_graph(builder.graph)
    builder.to_executable_ast(cache=cache)

    disk_cache = GeneratedAstCache(tmp_path)
    cached = disk_cache.load(key)

    assert cached is not None
    assert _exec_tree(cached)["answer"] == 42


def test_builder_executable_ast_cache_dir_surface(tmp_path) -> None:
    tree = _builder().to_executable_ast(cache_dir=tmp_path)

    assert _exec_tree(tree)["answer"] == 42


def test_generated_ast_cache_key_changes_for_semantic_inputs(tmp_path) -> None:
    cache = GeneratedAstCache(tmp_path)
    key = cache.key_for_builder_graph(_builder().graph)
    changed_source = cache.key_for_builder_graph(_builder("answer = 43\n").graph)
    changed_unroll = cache.key_for_builder_graph(_builder().graph, unroll=True)

    shifted = astichi.build()
    shifted.add.Root(
        astichi.compile(
            "answer = 42\n",
            file_name="tests/cache_case_shifted.py",
            line_number=5,
        )
    )
    changed_location = cache.key_for_builder_graph(shifted.graph)

    assert changed_source.digest != key.digest
    assert changed_unroll.digest != key.digest
    assert changed_location.digest != key.digest


def test_cache_distinguishes_staged_owners_with_identical_bound_trees(tmp_path) -> None:
    cache = GeneratedAstCache(tmp_path)

    def make(left: str, right: str):
        stage = astichi.build()
        for name, fn, slot in (("A", "first", left), ("B", "second", right)):
            piece = astichi.compile(f"def {fn}():\n astichi_import({slot})\n astichi_hole(a)")
            stage.add(name, piece.bind_identifier({slot: "y"}))
        builder = astichi.build()
        builder.add.Saved(stage.build())
        builder.add.Leaf(astichi.compile("return astichi_pass(x)").bind_identifier(x="x"))
        builder.Saved.A.a.add.Leaf()
        builder.Saved.B.a.add.Leaf()
        return builder

    original = cache.key_for_builder_graph(make("x", "z").graph)
    assert original == cache.key_for_builder_graph(make("x", "z").graph)
    assert original != cache.key_for_builder_graph(make("z", "x").graph)
    for first, second, expected in (("x", "z", (22, 11)), ("z", "x", (11, 22))):
        ns = _exec_tree(make(first, second).to_executable_ast(cache=cache))
        ns.update(x=11, y=22)
        assert (ns["first"](), ns["second"]()) == expected


def test_generated_ast_cache_manifest_mismatch_misses(tmp_path) -> None:
    cache = GeneratedAstCache(tmp_path)
    builder = _builder()
    key = cache.key_for_builder_graph(builder.graph)
    cache.store(key, builder.to_executable_ast())
    changed_manifest = dict(key.manifest)
    changed_manifest["python"] = dict(changed_manifest["python"])
    changed_manifest["python"]["cache_tag"] = "bad-cache-tag"
    mismatched_key = replace(key, manifest=changed_manifest)

    assert cache.load(mismatched_key) is None


def test_generated_ast_cache_corrupt_payload_misses(tmp_path) -> None:
    cache = GeneratedAstCache(tmp_path)
    key = cache.key_for_builder_graph(_builder().graph)
    cache.cache_dir.mkdir(exist_ok=True)
    cache._path_for_key(key).write_bytes(b"not a pickle")

    assert cache.load(key) is None


def test_generated_ast_cache_hit_returns_independent_tree(tmp_path) -> None:
    cache = GeneratedAstCache(tmp_path)
    builder = _builder()
    builder.to_executable_ast(cache=cache)

    first = builder.to_executable_ast(cache=cache)
    first.body[0].value.value = 0
    assert _exec_tree(first)["answer"] == 0

    second = builder.to_executable_ast(cache=cache)
    assert _exec_tree(second)["answer"] == 42


def test_builder_to_executable_ast_rejects_two_cache_surfaces(tmp_path) -> None:
    builder = _builder()

    with pytest.raises(ValueError, match="either cache or cache_dir"):
        builder.to_executable_ast(cache=GeneratedAstCache(tmp_path), cache_dir=tmp_path)


def test_cache_distinguishes_readers_after_a_shared_default_is_removed(tmp_path) -> None:
    cache = GeneratedAstCache(tmp_path)

    def build(key):
        first = astichi.build()
        first.add.Host(astichi.compile(
            "def record(cost, base):\n"
            " with astichi_hole(load) as astichi_fallback:\n"
            "  temp = astichi_pass(cost) + astichi_pass(base)\n"
            " astichi_hole(read)"
        ).bind_identifier(cost="rate", base="rate"))
        first.add.Read(astichi.compile(f"return astichi_pass({key}, outer_bind=True)"))
        first.Host.read.add.Read()
        saved = first.build()
        final = astichi.build()
        final.add.Saved(saved)
        final.add.Replace(astichi.compile("pass"))
        final.Saved.Host.load.add.Replace()
        return saved.emit(provenance=False), final

    cost_text, cost = build("cost")
    base_text, base = build("base")
    assert cost_text == base_text
    assert cache.key_for_builder_graph(cost.graph) != cache.key_for_builder_graph(base.graph)
    for builder, expected in [(cost, 7), (base, 9), (cost, 7)]:
        ns = _exec_tree(builder.to_executable_ast(cache=cache))
        assert ns["record"](7, 9) == expected


@pytest.mark.parametrize("shared_first", [False, True])
def test_cache_order_cannot_change_a_reused_owner(tmp_path, shared_first: bool) -> None:
    cache = GeneratedAstCache(tmp_path)

    def nested(reuse: bool):
        def layer():
            return astichi.compile(
                "with astichi_hole(load) as astichi_fallback:\n"
                " temp = astichi_pass(cost)\nastichi_hole(inner)"
            ).bind_identifier(cost="price")

        outer = layer()
        b = astichi.build()
        b.add.Top(astichi.compile("def record(cost):\n astichi_hole(top)"))
        b.add.A(outer)
        b.add.B(outer if reuse else layer())
        b.Top.top.add.A()
        b.A.inner.add.B()
        b.add.Read(astichi.compile("return astichi_pass(cost, outer_bind=True)"))
        b.B.inner.add.Read()
        b.add.Replace(astichi.compile("pass"))
        b.B.load.add.Replace()
        return b

    # The outer layer still declares the request, whichever build warms the cache.
    for reuse in (shared_first, not shared_first, shared_first):
        ns = _exec_tree(nested(reuse).to_executable_ast(cache=cache))
        ns["price"] = 41
        assert ns["record"](7) == 41

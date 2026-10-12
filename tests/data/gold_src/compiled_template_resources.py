"""Independent source/artifact assembly with params, ref and class identifiers."""

from __future__ import annotations

import os

import astichi
from support.golden_case import run_case

# The artifact runner owns explicit producer/consumer selection.
if "ARTIFACT_CONSUMER" not in os.environ:
    os.environ["ASTICHI_LOWER_ENGINE"] = "python"

SOURCES = {
    "root": "astichi_hole(body)",
    "class": """astichi_bind_external(slots)
class class_name__astichi_arg__:
    __slots__ = slots
    astichi_hole(body)
""",
    "init": """def __init__(self, params__astichi_param_hole__):
    astichi_hole(body)
""",
    "param": """def astichi_params(field_name__astichi_arg__):
    pass
""",
    "assignment": """astichi_import(self)
self.astichi_ref(external=target)._ = astichi_pass(source_name, outer_bind=True)
""",
}


def assemble(resources):
    builder = astichi.build()
    builder.add.Root(resources["root"])
    for order, (name, fields) in enumerate((("Pair", ("count", "label")),
                                           ("Triple", ("enabled", "count", "note")))):
        cls, init = f"Class{name}", f"Init{name}"
        builder.add(cls, resources["class"].bind(slots=fields),
                    arg_names={"class_name": name}, keep_names=(name,))
        builder.Root.body.add(cls, order=order)
        builder.add(init, resources["init"])
        builder.instance(cls).target("body").add(init)
        for index, field in enumerate(fields):
            param, assignment = f"Param{name}{index}", f"Assign{name}{index}"
            builder.add(param, resources["param"])
            builder.instance(init).target("params").add(param, order=index,
                arg_names={"field_name": field}, keep_names=(field,))
            builder.add(assignment, resources["assignment"])
            builder.instance(init).target("body").add(assignment, order=index,
                arg_names={"source_name": field}, bind={"target": field})
    return builder.build()


def build_case():
    originals = {key: astichi.compile(source, file_name="gold_src/compiled_template_resources.py",
                 keep_names=("self", "__slots__")) for key, source in SOURCES.items()}
    exporter, loader = getattr(astichi, "export_compiled_template", None), getattr(astichi, "load_compiled_template", None)
    assert callable(exporter) and callable(loader), "missing public compiled-template capability"
    resources = {key: loader(exporter(piece)) for key, piece in originals.items()}
    result = assemble(resources)
    reference = assemble(originals)
    assert result.emit(provenance=False) == reference.emit(provenance=False)
    assert result.materialize().emit(provenance=False) == reference.materialize().emit(provenance=False)
    return result


def validate_case(composable, materialized, pre_source, source):
    namespace = {}
    exec(compile(materialized.to_executable_ast(), "<compiled-template-golden>", "exec"), namespace)
    a = namespace["Pair"](3, "first")
    b = namespace["Pair"](9, "second")
    c = namespace["Triple"](False, 17, "third")
    assert (a.count, a.label, b.count, b.label) == (3, "first", 9, "second")
    assert (c.enabled, c.count, c.note) == (False, 17, "third")
    assert not hasattr(a, "__dict__") and not hasattr(c, "__dict__")
    assert "__astichi_" not in source


if __name__ == "__main__":
    raise SystemExit(run_case("compiled_template_resources.py", build_case, validate_case))

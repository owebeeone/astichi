"""Public Astichi probes. Capture history at authoring time only."""

import ast
import hashlib
import json
import os
from pathlib import Path
import sys
from textwrap import dedent

import astichi
from astichi.asttools import shapes

lifecycle = Path("../../../../yidl-lifecycle")
sources = lifecycle / "src/yidl_lifecycle/yidl/lifecycle_managed.yidl"
pieces = {}
edges = []


def capture(name, source):
    piece = astichi.compile(source)
    pieces[name] = dict(
        source=source,
        emitted=piece.emit(provenance=False),
        digest=hashlib.sha256(source.encode()).hexdigest(),
        syntax=ast.dump(ast.parse(source), include_attributes=True),
    )
    return piece


def insert(site, path, name, order, fragment=None):
    getattr(site.add, name)(order=order)
    edges.append(
        dict(site=path, payload=fragment or name, order=order, occurrence=len(edges))
    )


def closure_error(piece):
    try:
        piece.to_executable_ast()
    except ValueError as error:
        assert "unresolved" in str(error)
        return str(error)
    raise AssertionError("Missing required contribution accepted")


def composition():
    surfaces = capture(
        "Shapes",
        """astichi_hole(body)
x = astichi_hole(expr)
print(*astichi_hole(args), **astichi_hole(kwargs))
def name__astichi_arg__(params__astichi_param_hole__):
    if x:
        pass
    elif astichi_elif(branches):
        pass
""",
    )
    expected = dict(
        body=shapes.BLOCK,
        expr=shapes.SCALAR_EXPR,
        args=shapes.POSITIONAL_VARIADIC,
        kwargs=shapes.NAMED_VARIADIC,
        name=shapes.IDENTIFIER,
        params=shapes.PARAMETER,
        branches=shapes.ELIF_CLAUSE,
    )
    assert {
        p.name: p.shape for p in surfaces.demand_ports if p.name in expected
    } == expected, [(p.name, type(p.shape).__name__) for p in surfaces.demand_ports]
    pieces["Shapes"]["demands"] = [
        (p.name, type(p.shape).__name__, type(p.placement).__name__)
        for p in surfaces.demand_ports
    ]
    params = capture("Signature", "def f(params__astichi_param_hole__): pass")
    missing = closure_error(params)
    for i, signature in enumerate(("", "value, *, debug=False")):
        builder = astichi.build()
        builder.add.Signature(params)
        builder.add.Parameters(
            capture(f"Parameters{i}", f"def astichi_params({signature}): pass")
        )
        insert(
            builder.Signature.params,
            f"Signature{i}.params",
            "Parameters",
            0,
            f"Parameters{i}",
        )
        assert ast.unparse(builder.to_executable_ast().body[0].args) == signature

    b = astichi.build()
    root = capture("Root", "def f():\n astichi_hole(body)")
    assert root.describe().single_hole_named("body").address.ref_path == ()
    b.add.Root(root)
    b.add.Part(capture("Part", "astichi_hole(inner)"))
    insert(b.Root.body, "Root.body", "Part", 0)
    nested = b.build().describe().single_hole_named("inner").address.ref_path
    assert nested == ("Root", "Part")
    b.add.One(capture("One", "1"))
    b.add.Two(capture("Two", "2"))
    for name, order in [("One", 1), ("One", 0), ("Two", 0)]:
        insert(b.Part.inner, "Root.Part.inner", name, order)
    closed = b.build()
    assert closed.describe().single_hole_named("inner").address.ref_path == nested
    actual = closed.to_executable_ast()
    independent = capture("Closed", "def f():\n 1\n 2\n 1")
    assert ast.dump(actual) == ast.dump(independent.to_executable_ast())
    unknown = capture("Opaque", "print()").to_executable_ast().body[0].value
    assert isinstance(unknown, ast.Call)

    fallback = capture(
        "Default",
        """def validate():
    with astichi_hole(validate_body) as astichi_fallback:
        return True
""",
    )
    flag = fallback.describe().single_hole_named("validate_body").has_default
    assert ast.unparse(fallback.to_executable_ast()).endswith("return True")
    assert "astichi_fallback" in pieces["Default"]["emitted"]
    d = astichi.build()
    d.add.Default(
        capture(
            "NestedDefault",
            """def validate():
    with astichi_hole(validate_body) as astichi_fallback:
        astichi_hole(missing)
""",
        )
    )
    d.add.Empty(capture("Empty", "pass"))
    insert(d.Default.validate_body, "NestedDefault.validate_body", "Empty", 0)
    assert ast.unparse(d.to_executable_ast()).endswith("pass")
    return dict(
        default_flag=flag,
        missing_parameter=missing,
        nested=nested,
        order=ast.unparse(actual),
        independent_history=None,
        unsupported=ast.dump(unknown, include_attributes=True),
    )


def guarded_composition():
    b = astichi.build()
    root = capture(
        "Guard",
        """def apply(state):
    astichi_export(state)
    state._y_require_active_transaction(astichi_bind_external(group))
    astichi_hole(body)
""",
    )
    b.add.Guard(root.bind(group=1))
    b.add.Extension(
        capture("Extension", "astichi_import(state)\nastichi_hole(updates)")
    )
    insert(b.Guard.body, "Guard.body", "Extension", 0)
    b.add.First(capture("First", "astichi_import(state)\nstate._y_audit_working = 1"))
    b.add.Second(capture("Second", "astichi_import(state)\nstate._y_audit_working = 2"))
    for name in ("First", "Second"):
        insert(b.Extension.updates, "Guard.Extension.updates", name, 0)
    tree = b.to_executable_ast()
    expected = ast.parse("""def apply(state):
    state._y_require_active_transaction(1)
    state._y_audit_working = 1
    state._y_audit_working = 2
""")
    if ast.dump(tree) != ast.dump(expected):
        raise ValueError(
            ast.unparse(tree),
            "Guard.Extension.updates: binding, order or control flow changed",
        )
    guard, *updates = tree.body[0].body
    return dict(
        group=ast.literal_eval(guard.value.args[0]),
        writes=[ast.literal_eval(stmt.value) for stmt in updates],
        output=ast.unparse(tree),
    )


def materialize():
    source = sources.read_text().split("resource ManagedDefaultProperty = template $[")[
        1
    ]
    body, metadata = source.split("]$", 1)
    assert metadata.strip().startswith("{\n        keep VOID\n    }")
    piece = capture("ManagedDefaultProperty", "astichi_keep(VOID)\n" + dedent(body))
    piece.describe().single_hole_named("compare_guard")
    names = dict(
        property_getter_name="audit",
        property_setter_name="audit",
        property_setter_target_name="audit",
    )
    values = dict(
        tx_index=1, current_slot="_y_audit_current", working_slot="_y_audit_working"
    )
    bound = piece.bind_identifier(**names).bind(**values)
    return dict(
        names=names, values=values, output=ast.unparse(bound.to_executable_ast())
    )


if __name__ == "__main__":
    assert __debug__
    print(
        json.dumps(
            dict(
                engine=os.environ["ASTICHI_LOWER_ENGINE"],
                python=sys.version,
                observations=composition(),
                guard=guarded_composition(),
                template=materialize(),
                pieces=pieces,
                insertions=edges,
            )
        )
    )

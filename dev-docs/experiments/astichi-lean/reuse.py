"""Measure the cost of changing only the comparison contribution."""

import ast
import json

import astichi

from observe import capture, sources
from textwrap import dedent


def variants():
    text = sources.read_text().split("resource ManagedDefaultProperty = template $[")[1]
    source = "astichi_keep(VOID)\n" + dedent(text.split("]$")[0])
    root = (
        capture("Property", source)
        .bind_identifier(
            property_getter_name="audit",
            property_setter_name="audit",
            property_setter_target_name="audit",
        )
        .bind(
            tx_index=1, current_slot="_y_audit_current", working_slot="_y_audit_working"
        )
    )
    for label, body in [
        ("default", None),
        ("pass", "pass"),
        ("early", "return"),
        ("constant", "if False:\n return"),
        ("nested", "astichi_hole(inner)"),
        ("failure", "raise RuntimeError('writes require an active yidl transaction')"),
        ("suspend", "yield 3"),
    ]:
        b = astichi.build()
        b.add.Property(root)
        if body:
            b.add.Change(astichi.compile(body))
            b.Property.compare_guard.add.Change(order=0)
            if label == "nested":
                b.add.Extra(astichi.compile("if True:\n pass"))
                b.Change.inner.add.Extra(order=0)
        yield label, ast.unparse(b.to_executable_ast().body[-1])


if __name__ == "__main__":
    print(json.dumps(dict(variants())))

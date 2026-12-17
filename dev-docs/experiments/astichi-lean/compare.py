"""Executed by Lifecycle Python. No Lean imports or model predictions."""

import ast
import json
import sys

from lifecycle import admit, execute, gold, method


def prefix_key(node):
    """Recognise a synchronous, unconditional lookup with a literal group."""
    expected = ast.parse("""@audit.setter
def audit(self, value):
    state = self._y_state
    state._y_require_active_transaction(1)
""").body[0]
    # Restrict the tail to statements that cannot change the scope of the prefix.
    allowed = (
        ast.If,
        ast.Return,
        ast.Raise,
        ast.Pass,
        ast.Expr,
        ast.Assign,
        ast.Name,
        ast.Attribute,
        ast.Call,
        ast.Compare,
        ast.Eq,
        ast.IsNot,
        ast.Load,
        ast.Store,
        ast.Constant,
    )
    for stmt in node.body[2:]:
        for part in ast.walk(stmt):
            if not isinstance(part, allowed):
                return None
            if isinstance(part, ast.Name) and isinstance(part.ctx, ast.Store):
                if part.id not in ("current", "next_value"):
                    return None
    head = ast.parse(ast.unparse(node)).body[0]
    head.body = head.body[:2]
    try:
        key = ast.literal_eval(head.body[1].value.args[0])
    except (ValueError, AttributeError, IndexError):
        return None
    if type(key) is not int or key not in (0, 1):
        return None
    expected.body[1].value.args[0].value = key
    return key if ast.dump(head) == ast.dump(expected) else None


def inspect_case(source):
    tree = ast.parse(gold.read_text())
    target = method(tree)
    node = ast.parse(source).body[0]
    ast.increment_lineno(node, target.lineno - node.lineno)
    target.body = node.body
    assert ast.dump(node) == ast.dump(target)
    samples = [
        execute(tree, target, False, active, value)
        for active, value in [(None, 2), (0, 0), (0, 2), (1, 2), (0, 37)]
    ]

    def rejects(row):
        return (
            bool(row["error"])
            and row["current"] == 0
            and row["working"] is None
            and ["entered"] not in row["events"]
        )

    key = prefix_key(target)
    first = samples[0]
    return dict(
        exact=admit(target) is not None,
        key=key,
        wired=key is not None and first["mapping"][key] == first["expected_group"],
        inactive=all(map(rejects, samples[:3])),
        authorized=samples[3]["working"] == 2 and not samples[3]["error"],
        extra=rejects(samples[4]),
        samples=samples,
    )


if __name__ == "__main__":
    cases = json.load(sys.stdin)
    original = cases["default"]
    # Mutate both lookups outside the hole, retaining the same field declaration.
    cases["rare"] = original.replace(
        "transaction(1)", "transaction(0 if value == 37 else 1)"
    )
    cases["wrong"] = original.replace("transaction(1)", "transaction(0)")
    print(json.dumps({name: inspect_case(src) for name, src in cases.items()}))

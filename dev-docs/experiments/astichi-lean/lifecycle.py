"""Run in Lifecycle's own environment, with a fresh class per case."""

import ast
import inspect
import json
from pathlib import Path
import sys

data = Path("../../../../yidl-lifecycle/tests/data")
case = "yidl_transactional_completion_failures"
gold = data / "goldens/materialized" / case / "generated_output.py"
declaration = data / "gold_src" / (case + ".py")


def owner():
    (decl,) = [
        n.value
        for n in ast.walk(ast.parse(declaration.read_text()))
        if isinstance(n, ast.AnnAssign) and ast.unparse(n.target) == "audit"
    ]
    assert ast.unparse(decl.func) == "managed"
    return ast.literal_eval(decl.args[0])


def method(tree):
    (cls,) = [
        n
        for n in ast.walk(tree)
        if isinstance(n, ast.ClassDef) and n.name == "CompletionChild"
    ]
    (setter,) = [
        n
        for n in cls.body
        if isinstance(n, ast.FunctionDef)
        and n.name == "audit"
        and [ast.unparse(d) for d in n.decorator_list] == ["audit.setter"]
    ]
    return setter


def admit(node):
    """Allow two literal key positions only. Reject changes even in dead tails."""
    spec = ast.parse("""@audit.setter
def audit(self, value):
    state = self._y_state
    state._y_require_active_transaction(1)
    if state._y_audit_working is not VOID:
        current = state._y_audit_working
    else:
        current = state._y_audit_current
    next_value = value
    if current == next_value:
        return
    state._y_ensure_working_transaction(1)
    state._y_audit_working = next_value
""").body[0]
    try:
        ids = [ast.literal_eval(k) for k in keys(node)]
    except (ValueError, AttributeError, IndexError):
        return None
    if any(type(i) is not int or i not in (0, 1) for i in ids):
        return None
    for slot, i in zip(keys(spec), ids, strict=True):
        slot.value = i
    return ids if ast.dump(node) == ast.dump(spec) else None


def keys(node):
    return [stmt.value.args[0] for stmt in (node.body[1], node.body[5])]


def execute(tree, node, reverse, active, value):
    env = {"__name__": "guard_fixture"}
    exec(compile(ast.fix_missing_locations(tree), gold.name, "exec"), env)
    build = env["build_lifecycle_class"]
    mapping = (env["DEFAULT_TRANSACTION"], "audit")
    expected_group = mapping.index(owner())
    supplied = mapping[::-1] if reverse else mapping
    kw = dict.fromkeys(list(inspect.signature(build).parameters)[1:])
    kw.update(
        _CompletionChild_tx_keys=supplied,
        _CompletionChild_annotations={},
        _CompletionChild_init_annotations={},
    )
    cls = build(type("Child", (), {}), **kw)
    obj = cls(audit=0)
    state = obj._y_state
    actual = state.__yidl_tx_index_to_key__
    assert actual == supplied
    if active is not None:
        obj._y_get_transaction_manager().begin(mapping[active])
    events = []
    code = cls.audit.fset.__code__

    def trace(frame, event, arg):
        if (
            event == "call"
            and frame.f_code is state._y_require_active_transaction.__code__
        ):
            events.append(["lookup", mapping.index(actual[frame.f_locals["tx_index"]])])
        if (
            event == "line"
            and frame.f_code is code
            and frame.f_lineno == node.body[2].lineno
        ):
            events.append(["entered"])
        return trace

    error = None
    old = sys.gettrace()
    sys.settrace(trace)
    try:
        obj.audit = value
    except RuntimeError as exc:
        error = str(exc)
        assert error == "writes require an active yidl transaction"
    finally:
        sys.settrace(old)
    working = state._y_audit_working
    if working is env["VOID"]:
        working = None
    else:
        events.append(["write", working])
    return dict(
        active=active,
        value=value,
        error=error,
        events=events,
        current=state._y_audit_current,
        working=working,
        mapping=[mapping.index(k) for k in actual],
        expected_group=expected_group,
    )


def probe(template):
    original = ast.parse(gold.read_text())
    baseline = method(original)
    assert ast.dump(baseline) == ast.dump(ast.parse(template).body[-1])
    assert owner() == "audit"
    rows = []
    for label, indices, reverse, active, value in [
        ("idle", (), False, None, 2),
        ("equal", (), False, 0, 0),
        ("different", (), False, 0, 2),
        ("allowed", (), False, 1, 2),
        ("shortcut", (), False, 1, 0),
        ("first", (0,), False, 0, 0),
        ("both", (0, 1), False, 0, 2),
        ("second", (1,), False, 0, 2),
        ("swapped", (), True, 0, 2),
    ]:
        tree = ast.parse(gold.read_text())
        node = method(tree)
        for index in indices:
            keys(node)[index].value = 0
        ids = admit(node)
        assert ids is not None
        row = execute(tree, node, reverse, active, value)
        mismatch = [
            i
            for i, key in enumerate(ids)
            if row["mapping"][key] != row["expected_group"]
        ]
        assert mismatch == ([0, 1] if reverse else list(indices))
        rows.append(
            dict(label=label, keys=ids, mismatch=mismatch, site=node.lineno, **row)
        )
    assert rows[5]["error"] is None and rows[6]["working"] == 2
    assert rows[7]["error"] and rows[7]["mismatch"] == [1]
    refused = {}
    for label, source in [
        ("shadow", "def update():\n state = self\n state._y_audit_working = value"),
        ("generator", "yield value"),
        ("handler", "try:\n pass\nexcept RuntimeError:\n pass"),
    ]:
        tree = ast.parse(gold.read_text())
        node = method(tree)
        change = ast.parse(source).body[0]
        if isinstance(change, ast.Try):
            change.body = node.body
            node.body = [change]
        elif isinstance(change, ast.FunctionDef):
            node.body[-1:] = [change, ast.parse("update()").body[0]]
        else:
            node.body.insert(2, change)
        assert admit(node) is None
        compile(ast.fix_missing_locations(tree), gold.name, "exec")
        refused[label] = ast.unparse(change)
    return dict(python=sys.version, owner=owner(), rows=rows, refused=refused)


if __name__ == "__main__":
    print(json.dumps(probe(json.load(sys.stdin)["template"]["output"])))

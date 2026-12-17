"""End-to-end authoring cases. All Lean definitions come from the observer."""

import ast
import json
import sys
from textwrap import dedent

import astichi
from observe import sources
from open_fragments import Assembly, Fragment, SLOT_NAMES, SETTER_NAMES
from translate import Translation
from open_contract import Guard


# The application reads the declaration and the runtime group map separately.
def property_source() -> str:
    body, metadata = (
        sources.read_text()
        .split("resource ManagedDefaultProperty = template $[")[1]
        .split("]$", 1)
    )
    assert metadata.strip().startswith("{\n        keep VOID\n    }")
    return "astichi_keep(VOID)\n" + dedent(body)


def property_case(source: str, index: int = 1) -> Assembly:
    a = Assembly(Fragment.compile("Property", source))
    a.bind("Property", names=SETTER_NAMES, values={**SLOT_NAMES, "tx_index": index})
    return a


setter_contract = Guard("tx_index", "compare_guard")
simple_contract = Guard("group", "body")
guard_source = """def apply(state):
    astichi_export(state)
    state._y_require_active_transaction(astichi_bind_external(group))
    astichi_hole(body)
"""


def before() -> str:
    # No binding, insertion or materialisation in this process.
    lines = ["import Open", "open Open"]
    for name, source, contract in [
        ("PropertyRule", property_source(), setter_contract),
        ("SimpleRule", guard_source, simple_contract),
    ]:
        assembly = Assembly(Fragment.compile("Root", source))
        lines.extend(
            [
                f"namespace {name}",
                assembly.lean(),
                contract.prove(assembly),
                f"end {name}",
                f"#print axioms {name}.openGuard",
                f"#print axioms {name}.activeGuard",
            ]
        )
    return "\n".join(lines)


def guard_contract(a: Assembly, owner: int) -> str:
    return setter_contract.apply(a, "PropertyRule", owner, closed=True)


def closed_model(a: Assembly) -> tuple[str, str]:
    # Do the symbolic work first. Only then ask Astichi to materialise.
    app = a.application(closing=True)
    assert not app.parameters
    output = a.close()
    flat = Translation(output)
    assert not flat.issues and not flat.sites and not flat.keys, flat.issues
    declaration = app.declaration("complete") + "\n" + flat.definition("Output")
    return (
        output,
        declaration + "\ntheorem materialized : model_complete = piece_Output := rfl\n",
    )


def examples(owner: int):
    simple = Assembly(Fragment.compile("Guard", guard_source))
    simple.bind("Guard", values={"group": 1})
    simple.add(
        "Guard",
        "body",
        Fragment.compile("Forward", "astichi_import(state)\nastichi_hole(writes)"),
    )
    for name, value in [("One", 1), ("Two", 2)]:
        simple.add(
            "Forward",
            "writes",
            Fragment.compile(
                name, f"astichi_import(state)\nstate._y_audit_working = {value}"
            ),
        )
    yield "Simple", simple, simple_contract.apply(
        simple, "SimpleRule", owner, closed=True
    ) + """
theorem orderedWrites :
    (execute model_complete ⟨id, fun _ => true⟩ 0 0 initial).2.trace =
      [.lookup 1, .entered, .write 1, .write 2] := rfl
""", True
    late = Assembly(Fragment.compile("Guard", guard_source))
    late.add("Guard", "body", Fragment.compile("Empty", "pass"))
    late.bind("Guard", values={"group": 1})
    yield "LateBinding", late, simple_contract.apply(
        late, "SimpleRule", owner, closed=True
    ), True
    erased = Assembly(
        Fragment.compile(
            "Root",
            """def f(state):
    with astichi_hole(body) as astichi_fallback:
        state._y_require_active_transaction(astichi_bind_external(group))
""",
        )
    )
    erased.add("Root", "body", Fragment.compile("Empty", "pass"))
    yield "ErasedKey", erased, """
theorem independent (i : Nat) :
    model_stage0 i (some piece_Empty) = model_complete := rfl
""", True
    source = property_source()
    root = property_case(source)
    yield "DefaultCase", root, guard_contract(root, owner) + """
theorem activeWrite :
    (execute model_complete ⟨id, fun _ => true⟩ 0 2 initial).2.fields 0 = ⟨0,some 2⟩ := rfl
theorem equalReturn :
    (execute model_complete ⟨id, fun _ => true⟩ 0 0 initial).1 = .returned 0 := rfl
""", True
    # Enter via public Composable objects too, including a partially specialised one.
    inspected = Assembly(Fragment.inspect("Imported", root.parts["Property"].piece))
    inspected.bind("Imported", names=SETTER_NAMES, values={**SLOT_NAMES, "tx_index": 1})
    yield "Inspected", inspected, guard_contract(inspected, owner), True
    bound = Assembly(Fragment.inspect("Imported", root.bound("Property")))
    bound.add(
        "Imported", "compare_guard", Fragment.inspect("Skip", astichi.compile("pass"))
    )
    yield "Prebound", bound, guard_contract(bound, owner), True
    nested = property_case(source)
    nested.add(
        "Property",
        "compare_guard",
        Fragment.compile(
            "Comparison",
            """if astichi_pass(current, outer_bind=True) == astichi_pass(next_value, outer_bind=True):
    return
astichi_hole(update)
""",
        ),
    )
    assert "update" in nested.open_term()
    nested.add(
        "Comparison", "update", Fragment.compile("Extension", "astichi_hole(inner)")
    )
    assert "inner" in nested.open_term()
    nested.add("Extension", "inner", Fragment.compile("Second", "pass"), 2)
    nested.add("Extension", "inner", Fragment.compile("First", "pass"), 1)
    yield "NestedCase", nested, guard_contract(nested, owner) + """
theorem compareAndWrite :
    (execute model_complete ⟨id, fun _ => true⟩ 0 2 initial).2.fields 0 = ⟨0,some 2⟩ := rfl
theorem equalReturn :
    (execute model_complete ⟨id, fun _ => true⟩ 0 0 initial).1 = .returned 0 := rfl
""", True
    for label, snippet in [
        ("NoComparison", "pass"),
        ("Stop", "return"),
        ("Throw", "raise RuntimeError('writes require an active yidl transaction')"),
        ("Suspension", "yield 3"),
        ("Shadow", "state = self"),
        ("Opaque", "print()"),
        ("Catch", "try:\n pass\nexcept RuntimeError:\n pass"),
    ]:
        a = property_case(source)
        a.add("Property", "compare_guard", Fragment.compile("Change", snippet))
        admitted = label in ("NoComparison", "Stop", "Throw")
        assert ("unsupported" not in a.history[-1]) == admitted
        yield label, a, guard_contract(a, owner), admitted
    for name, src, index, v, effect in [
        (
            "WrongFirst",
            source.replace("astichi_bind_external(tx_index)", "0", 1),
            1,
            0,
            ".1 = .returned 0",
        ),
        ("WrongBoth", source, 0, 2, ".2.fields 0 = ⟨0, some 2⟩"),
    ]:
        a = property_case(src, index)
        yield name, a, f"""
theorem witness : (execute model_complete unrelated 0 {v} initial){effect} := rfl
theorem unsafeBinding : ¬ Protects model_complete unrelated {owner} := by
  intro h
  have err := (h 0 {v} initial rfl).1
  contradiction
""", True
    fallback = Assembly(
        Fragment.compile(
            "Fallback",
            """def validate():
    with astichi_hole(body) as astichi_fallback:
        raise RuntimeError('reject')
""",
        )
    )
    yield "Absent", fallback, """
theorem raises : (execute model_complete unrelated 0 0 initial).1 = .runtimeError := rfl
""", True
    supplied = Assembly(fallback.parts["Fallback"])
    supplied.add("Fallback", "body", Fragment.compile("Empty", "pass"))
    yield "Present", supplied, """
theorem normal : (execute model_complete unrelated 0 0 initial).1 = .normal := rfl
theorem notAlways : ¬ (∀ h, (execute (model_stage0 h) unrelated 0 0 initial).1 = .runtimeError) := by
  intro h
  have falseCase := h (some nop)
  contradiction
""", True
    dormant = Assembly(
        Fragment.compile(
            "Outer",
            """with astichi_hole(body) as astichi_fallback:
    astichi_hole(unused)
""",
        )
    )
    dormant.add("Outer", "body", Fragment.compile("Use", "pass"))
    yield "Discarded", dormant, """
theorem independent (unfilled : Block) :
    model_stage0 (some piece_Use) unfilled = model_complete := rfl
""", True
    ordered = Assembly(Fragment.compile("Block", "astichi_hole(body)"))
    early = Fragment.compile("Early", "return")
    ordered.add("Block", "body", Fragment.compile("Later", "raise RuntimeError()"), 1)
    ordered.add("Block", "body", early, 0)
    ordered.add("Block", "body", early, 1)
    yield "Ordered", ordered, """
theorem orderedReturn : (execute model_complete unrelated 0 0 initial).1 = .returned 0 := rfl
""", True


def structural():
    surface = Assembly(
        Fragment.inspect(
            "Surfaces",
            astichi.compile("""astichi_hole(body)
x = astichi_hole(expr)
print(*astichi_hole(args), **astichi_hole(kwargs))
def name__astichi_arg__(params__astichi_param_hole__):
    if False:
        pass
    elif astichi_elif(branches):
        pass
"""),
        )
    )
    surface.bind("Surfaces", names={"name": "run"})
    for hole, name, code in [
        ("body", "Part", "pass"),
        ("expr", "Value", "1"),
        ("args", "Args", "astichi_funcargs(2)"),
        ("kwargs", "Keywords", 'astichi_funcargs(end="")'),
        ("params", "Params", "def astichi_params(value, *, debug=False): pass"),
        ("branches", "Branch", "def astichi_elif():\n if True: pass"),
    ]:
        surface.add("Surfaces", hole, Fragment.compile(name, code))
    assert all(
        shape in surface.lean()
        for shape in (
            ".identifier",
            ".parameter",
            ".block",
            ".scalar",
            ".positional",
            ".named",
            ".elifClause",
        )
    )
    output = surface.close()
    assert ast.dump(ast.parse(output)) == ast.dump(ast.parse("""pass
x = 1
print(2, end='')
def run(value, *, debug=False):
    if False:
        pass
    elif True:
        pass
"""))
    yield "Surfaces", surface, output, """
theorem populated : signature_7_params = some ["value, *, debug=False"] := rfl
"""
    params = Assembly(
        Fragment.compile("Signature", "def f(params__astichi_param_hole__): pass")
    )
    try:
        params.close()
    except ValueError as error:
        assert "unresolved" in str(error)
    else:
        raise AssertionError("missing signature unexpectedly closed")
    params.add(
        "Signature", "params", Fragment.compile("Empty", "def astichi_params(): pass")
    )
    output = params.close()
    assert ast.unparse(ast.parse(output).body[0].args) == ""
    yield "Signature", params, output, """
theorem missing : signature_0_params = none := rfl
theorem empty : signature_1_params = some [] := rfl
"""


def collect(owner: int):
    cases = {}
    for name, a, proofs, close in examples(owner):
        generated = a.lean()
        output = None
        if close:
            output, closed = closed_model(a)
            generated += "\n" + closed
        cases[name] = dict(
            lean=generated + "\n" + proofs, output=output, history=a.history
        )
    for name, a, output, proofs in structural():
        cases[name] = dict(
            lean=a.lean() + "\n" + proofs, output=output, history=a.history
        )
    return cases


if __name__ == "__main__":
    print(
        before() if sys.argv[1] == "before" else json.dumps(collect(int(sys.argv[1])))
    )

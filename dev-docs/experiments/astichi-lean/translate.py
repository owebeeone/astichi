"""Translate authored Astichi syntax to open Lean functions, before assembly."""

from __future__ import annotations

import ast
import unicodedata
from dataclasses import dataclass


class Unsupported(ValueError):
    """No interpretation in this subset. Keep the source in the structural model."""


def same(node: ast.AST, text: str) -> bool:
    return ast.dump(node) == ast.dump(ast.parse(text).body[0])


def sequence(terms: list[str]) -> str:
    result = "nop"
    for term in reversed(terms):
        result = f"(chain {term} {result})"
    return result


@dataclass(frozen=True)
class Site:
    name: str
    line: int
    column: int
    ancestors: tuple[str, ...]
    default: bool
    values_available: bool

    @property
    def binder(self) -> str:
        return "hole_" + self.name

    @property
    def type(self) -> str:
        return "Option Block" if self.default else "Block"


def identifier(name: str) -> str:
    if not name.isascii() or not name.isidentifier():
        raise Unsupported(f"identifier outside the Lean adapter alphabet: {name!r}")
    return name


def check_constructor_binding(name: str) -> None:
    """Conservative admission for names that can hide the builtin exception."""
    # Python normalises identifiers while parsing. Astichi may strip a
    # marker before emitting source. Do not infer safety for marked names.
    effective = unicodedata.normalize("NFKC", name)
    if (
        effective == "RuntimeError"
        or "__astichi_" in effective
        or not effective.isidentifier()
    ):
        raise Unsupported(f"possible RuntimeError capture by {name!r}")


def target(node: ast.expr) -> str | None:
    match node:
        case ast.Call(ast.Name("astichi_hole"), [ast.Name(name)], []):
            return identifier(name)
    return None


# Restrict attribute roles explicitly. The independent declaration checks their
# concrete names. These operations refer to one shared scalar field.
read = """if state.astichi_ref(external=working_slot) is not VOID:
    current = state.astichi_ref(external=working_slot)
else:
    current = state.astichi_ref(external=current_slot)"""
write = "state.astichi_ref(external=working_slot)._ = next_value"
read_closed = read.replace(
    "astichi_ref(external=working_slot)", "_y_audit_working"
).replace("astichi_ref(external=current_slot)", "_y_audit_current")
write_closed = "state._y_audit_working = next_value"


def matches_slots(node: ast.stmt, template: str, closed: str, authored: bool) -> bool:
    """Public emit() may expand external references or keep bound slot markers."""
    if same(node, template if authored else closed):
        return True
    emitted = template
    for slot, attr in (
        ("working_slot", "_y_audit_working"),
        ("current_slot", "_y_audit_current"),
    ):
        arg = f"astichi_bind_external({slot})" if authored else repr(attr)
        emitted = emitted.replace(f"external={slot}", arg)
    return same(node, emitted)


class Translation:
    """One lexical scope. Inserts cannot assign locals of the enclosing setter."""

    def __init__(self, source: str):
        self.sites: dict[str, Site] = {}
        self.keys: list[str] = []
        self.key_uses: dict[str, list[tuple[str, ...]]] = {}
        self.issues: list[str] = []
        self.setter = False
        self.authored = False
        self.terms: list[str] = []
        self.line = 1
        self.needs_values = False
        self.import_state = False
        self.export_state = False
        self.state_scope = False
        self.loaded = False
        self.prepared = False
        try:
            nodes = ast.parse(source).body
            if not nodes:
                raise Unsupported("empty source without an explicit pass")
            nodes = self.scope(nodes)
            self.terms = self.statements(nodes, (), top=True)
        except (Unsupported, SyntaxError) as exc:
            self.issues.append(f"line {self.line}: {exc}")

    def scope(self, nodes: list[ast.stmt]) -> list[ast.stmt]:
        # Project the setter only, retain the entire property in Source.
        if same(nodes[0], "astichi_import(state)"):
            self.import_state = self.state_scope = True
            return nodes[1:]
        if len(nodes) == 3 and same(nodes[0], "astichi_keep(VOID)"):
            nodes = nodes[1:]
        if len(nodes) == 2 and isinstance(nodes[0], ast.FunctionDef):
            getter = nodes[0]
            if [ast.unparse(d) for d in getter.decorator_list] != ["property"]:
                raise Unsupported("getter registration")
            if getter.name not in ("property_getter_name__astichi_arg__", "audit"):
                raise Unsupported("getter name")
            nodes = nodes[1:]
        if len(nodes) != 1 or not isinstance(nodes[0], ast.FunctionDef):
            return nodes
        fn = nodes[0]
        self.line = fn.lineno
        # A name hole is checked again on each actual identifier binding.
        check_constructor_binding(fn.name.removesuffix("__astichi_arg__"))
        if fn.name in ("astichi_params", "astichi_elif"):
            raise Unsupported("structural payload, not an executable statement")
        if fn.type_params or fn.returns is not None:
            raise Unsupported("function type parameters or result annotations")
        if not fn.decorator_list and ast.unparse(fn.args) == "state":
            self.state_scope = True
            self.export_state = same(fn.body[0], "astichi_export(state)")
            return fn.body[1:] if self.export_state else fn.body
        if not fn.decorator_list and ast.unparse(fn.args) == "":
            return fn.body
        self.authored = fn.name == "property_setter_name__astichi_arg__"
        expected = (
            "property_setter_target_name__astichi_arg__.setter"
            if self.authored
            else "audit.setter"
        )
        if (
            fn.name not in ("audit", "property_setter_name__astichi_arg__")
            or [ast.unparse(d) for d in fn.decorator_list] != [expected]
            or ast.unparse(fn.args) != "self, value"
            or not same(fn.body[0], "state = self._y_state")
        ):
            raise Unsupported("unrecognised function or setter binding")
        self.setter = True
        return fn.body[1:]

    def index(self, node: ast.expr, ancestry: tuple[str, ...]) -> str:
        match node:
            case ast.Constant(value=n) if type(n) is int and n >= 0:
                return str(n)
            case ast.Call(ast.Name("astichi_bind_external"), [ast.Name(name)], []):
                name = identifier(name)
                self.key_uses.setdefault(name, []).append(ancestry)
                if name not in self.keys:
                    self.keys.append(name)
                return "key_" + name
        raise Unsupported("transaction index must be an external or a natural literal")

    def site(
        self,
        name: str,
        node: ast.stmt,
        ancestry: tuple[str, ...],
        fallback: list[ast.stmt] | None = None,
    ) -> str:
        if name in self.sites:
            raise Unsupported(f"ambiguous repeated hole {name}")
        site = Site(
            name,
            node.lineno,
            node.col_offset,
            ancestry,
            fallback is not None,
            self.loaded and self.prepared,
        )
        self.sites[name] = site
        if fallback is None:
            return site.binder
        body = sequence(self.statements(fallback, (*ancestry, name)))
        return f"(choose {site.binder} {body})"

    def statements(
        self, nodes: list[ast.stmt], ancestry: tuple[str, ...], *, top=False
    ) -> list[str]:
        terms = []
        for node in nodes:
            self.line = node.lineno
            term = self.statement(node, ancestry)
            if self.setter and top:
                self.loaded |= matches_slots(node, read, read_closed, self.authored)
                self.prepared |= same(node, "next_value = value")
            terms.append(term)
        return terms

    def statement(self, node: ast.stmt, ancestry: tuple[str, ...]) -> str:
        match node:
            case ast.Pass():
                return "nop"
            case ast.Return(value=None) | ast.Return(value=ast.Constant(value=None)):
                return "ret"
            case ast.Raise(
                ast.Call(ast.Name("RuntimeError"), args, []), None
            ) if not args or (
                len(args) == 1
                and isinstance(args[0], ast.Constant)
                and type(args[0].value) is str
            ):
                return "fail"
            case ast.Expr(value=value) if (name := target(value)) is not None:
                return self.site(name, node, ancestry)
            case ast.With([ast.withitem(expr, ast.Name("astichi_fallback"))], body) if (
                name := target(expr)
            ) is not None:
                return self.site(name, node, ancestry, body)
            case ast.If(ast.Constant(value=v), yes, no) if type(v) is bool:
                # Check both bodies even if unreachable. A yield changes the scope.
                left = sequence(self.statements(yes, ancestry))
                right = sequence(self.statements(no, ancestry))
                return left if v else right
        if isinstance(node, ast.If) and ast.unparse(node.test) == (
            "astichi_pass(current, outer_bind=True) == astichi_pass(next_value, outer_bind=True)"
        ):
            self.needs_values = True
            return f"(compareValues {sequence(self.statements(node.body, ancestry))} {sequence(self.statements(node.orelse, ancestry))})"
        if self.setter or self.state_scope:
            match node:
                case ast.Assign(
                    [ast.Attribute(ast.Name("state"), "_y_audit_working")],
                    ast.Constant(value=v),
                ) if (
                    type(v) is int and v >= 0
                ):
                    return f"(store (fun _ => {v}))"
                case ast.Expr(
                    ast.Call(ast.Attribute(ast.Name("state"), method), [arg], [])
                ):
                    if method == "_y_require_active_transaction":
                        return f"(requireTx {self.index(arg, ancestry)})"
                    if method == "_y_ensure_working_transaction":
                        return f"(ensureTx {self.index(arg, ancestry)})"
        if self.setter:
            match node:
                case ast.If() if matches_slots(node, read, read_closed, self.authored):
                    return "readSlot"
                case ast.Assign() if same(node, "next_value = value"):
                    return "prepare"
                case ast.Assign() if matches_slots(
                    node, write, write_closed, self.authored
                ):
                    if not self.prepared:
                        raise Unsupported("uninitialised next_value")
                    return "(store Frame.candidate)"
                case ast.If(
                    ast.Compare(
                        ast.Name("current"), [ast.Eq()], [ast.Name("next_value")]
                    ),
                    yes,
                    no,
                ):
                    if not self.loaded or not self.prepared:
                        raise Unsupported("comparison operands not initialised")
                    return f"(compareValues {sequence(self.statements(yes, ancestry))} {sequence(self.statements(no, ancestry))})"
        raise Unsupported(f"unsupported effect or binding {ast.unparse(node)[:100]}")

    def definition(self, name: str) -> str:
        if self.issues:
            raise Unsupported(str(self.issues))
        params = [f"(key_{k} : Nat)" for k in self.keys]
        params.extend(f"({s.binder} : {s.type})" for s in self.sites.values())
        return (
            f"def piece_{name} {' '.join(params)} : Block :=\n  {sequence(self.terms)}"
        )

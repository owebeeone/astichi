"""Optional observer. One authoring operation updates both Astichi and Lean."""

from __future__ import annotations

import ast
from dataclasses import dataclass, field
import json

import astichi
from astichi.asttools import shapes
from record_effects import Records

from translate import (
    Translation,
    Unsupported,
    check_constructor_binding,
    identifier,
    sequence,
)

SETTER_NAMES = dict(
    property_getter_name="audit",
    property_setter_name="audit",
    property_setter_target_name="audit",
)
SLOT_NAMES = dict(current_slot="_y_audit_current", working_slot="_y_audit_working")

SHAPES = {
    shapes.BLOCK: ".block",
    shapes.SCALAR_EXPR: ".scalar",
    shapes.POSITIONAL_VARIADIC: ".positional",
    shapes.NAMED_VARIADIC: ".named",
    shapes.PARAMETER: ".parameter",
    shapes.ELIF_CLAUSE: ".elifClause",
    shapes.IDENTIFIER: ".identifier",
}


def quote(value: str) -> str:
    # Lean string literals have different control escapes from JSON.
    return (
        '"'
        + "".join(
            f"\\x{ord(c):02x}" if ord(c) < 32 else "\\" + c if c in '"\\' else c
            for c in value
        )
        + '"'
    )


def strings(values) -> str:
    return "[" + ", ".join(map(quote, values)) + "]"


@dataclass
class Fragment:
    name: str
    source: str
    piece: astichi.Composable
    history: bool = True
    translation: Translation = field(init=False)
    issues: list[str] = field(init=False)
    records: Records | None = field(init=False)

    def __post_init__(self):
        identifier(self.name)
        self.translation = Translation(self.source)
        self.issues = list(self.translation.issues)
        self.records = Records.inspect(self.name, self.piece.tree)
        if self.records:
            # A record projection cannot be substituted for a scalar setter block.
            self.issues = ["record domain, unavailable as a scalar block"]
            if self.records.remaining:
                self.issues.append("partial projection, unmodelled record effects")
            if self.records.limitation:
                self.issues.append(self.records.limitation)
        self.notes = (
            []
            if self.history
            else ["emitted view only, previous assembly history unavailable"]
        )
        if self.translation.setter:
            self.notes.append(
                "setter body only, getter and property dispatch are external"
            )
        if self.translation.needs_values:
            self.notes.append(
                "requires initialised current and next_value from enclosing setter"
            )
        if self.translation.import_state:
            self.notes.append("requires enclosing state export")

    @classmethod
    def compile(cls, name: str, source: str) -> Fragment:
        return cls(name, source, astichi.compile(source))

    @classmethod
    def inspect(cls, name: str, piece: astichi.Composable) -> Fragment:
        return cls(name, piece.emit(provenance=False), piece, False)

    def is_signature_payload(self) -> bool:
        try:
            nodes = ast.parse(self.source).body
        except SyntaxError:
            return False
        return (
            len(nodes) == 1
            and isinstance(nodes[0], ast.FunctionDef)
            and nodes[0].name == "astichi_params"
            and not self.piece.describe().demand_ports
        )

    def lean(self) -> str:
        desc = self.piece.describe()
        ports = []
        for h in desc.holes:
            ports.append((h.name, h.port.shape, h.address.ref_path))
        for demand in desc.demand_ports:
            if not any(
                (name, shape) == (demand.name, demand.shape) for name, shape, _ in ports
            ):
                ports.append((demand.name, demand.shape, ()))
        # Source sites include demands invisible to a descriptor under a fallback.
        for site in self.translation.sites.values():
            if not any(name == site.name for name, _, _ in ports):
                ports.append((site.name, shapes.BLOCK, site.ancestors))
        encoded = ", ".join(
            f"⟨{quote(name)}, {SHAPES[shape]}, {strings(path)}⟩"
            for name, shape, path in ports
        )
        try:
            syntax = ast.dump(ast.parse(self.source), include_attributes=True)
        except SyntaxError:
            syntax = ""
        record = (
            f"def source_{self.name} : Tree := .fragment "
            f"⟨{quote(self.name)}, {quote(self.source)}, {quote(syntax)}, [{encoded}], {strings(self.issues + self.notes)}⟩"
        )
        if self.is_signature_payload():
            args = ast.unparse(ast.parse(self.source).body[0].args)
            record += f"\ndef params_{self.name} : List String := {strings([args] if args else [])}"
        if self.issues:
            if self.records:
                record += "\n" + self.records.lean()
                if not self.records.remaining:
                    return record + f"\ndef effects_{self.name} := {self.name}.inputs"
            return record + f"\ndef effects_{self.name} := unknown source_{self.name}"
        return record + "\n" + self.translation.definition(self.name)


@dataclass(frozen=True)
class Insertion:
    parent: str
    site: str
    child: str
    order: int
    occurrence: int


@dataclass
class Application:
    expression: str
    parameters: dict[str, str]
    paths: dict[str, str]

    def declaration(self, name: str) -> str:
        args = " ".join(f"({p} : {t})" for p, t in self.parameters.items())
        return f"def model_{identifier(name)} {args} : Block := {self.expression}"


class Assembly:
    """A tree of named instances. Every insertion records a fresh occurrence."""

    def __init__(self, root: Fragment):
        self.root = root.name
        self.parts = {root.name: root}
        self.bindings = {}
        self.identifiers = {}
        self.edges: list[Insertion] = []
        self.history = []
        self.record()

    def bind(self, instance: str, *, values=None, names=None) -> None:
        values, names = dict(values or {}), dict(names or {})
        if any(type(v) not in (str, int) for v in values.values()) or any(
            type(n) is not str for n in names.values()
        ):
            raise Unsupported("only string and integer bindings admitted")
        if (
            set(values) & self.bindings.get(instance, {}).keys()
            or set(names) & self.identifiers.get(instance, {}).keys()
        ):
            raise ValueError("duplicate binding")
        self.bound(instance, values, names)
        self.bindings.setdefault(instance, {}).update(values)
        self.identifiers.setdefault(instance, {}).update(names)
        self.record()

    def bound(self, instance, values=None, names=None):
        obj = self.parts[instance].piece
        ids = {**self.identifiers.get(instance, {}), **(names or {})}
        args = {**self.bindings.get(instance, {}), **(values or {})}
        if ids:
            obj = obj.bind_identifier(**ids)
        return obj.bind(**args) if args else obj

    def add(self, parent: str, site: str, piece: Fragment, order: int = 0) -> None:
        if type(order) is not int:
            raise ValueError("order must be integral")
        if piece.name in self.parts and self.parts[piece.name] is not piece:
            raise ValueError("reuse the same instance or choose a new name")

        def reaches(start):
            return start == parent or any(
                reaches(e.child) for e in self.edges if e.parent == start
            )

        if reaches(piece.name):
            raise ValueError("cyclic insertion")
        self.parts[parent].piece.describe().single_hole_named(site)
        new = piece.name not in self.parts
        self.parts[piece.name] = piece
        self.edges.append(Insertion(parent, site, piece.name, order, len(self.edges)))
        try:
            self.builder()
        except Exception:
            self.edges.pop()
            if new:
                del self.parts[piece.name]
            raise
        self.record()

    def builder(self):
        b = astichi.build()
        for name in self.parts:
            b.add(name, self.bound(name))
        for e in self.edges:
            h = self.parts[e.parent].piece.describe().single_hole_named(e.site)
            b.target(h.with_root_instance(e.parent)).add(e.child, order=e.order)
        return b

    def children(self, parent, site):
        return sorted(
            (e for e in self.edges if e.parent == parent and e.site == site),
            key=lambda e: (e.order, e.occurrence),
        )

    def tree(self, name=None):
        name = name or self.root
        value = f"source_{name}"
        for mapping in (self.identifiers, self.bindings):
            for key, supplied in mapping.get(name, {}).items():
                value = (
                    f"(Tree.bind {value} {quote(key)} {quote(json.dumps(supplied))})"
                )
        for e in self.edges:
            if e.parent == name:
                value = (
                    f"(Tree.insert {value} {strings([name,e.site])} ({e.order}) "
                    f"{e.occurrence} {self.tree(e.child)})"
                )
        return value

    def application(self, *, closing=False) -> Application:
        params, paths = {}, {}

        def visit(
            name, path, occurrence, values_available=False, state_available=False
        ):
            piece = self.parts[name]
            t = piece.translation
            for slot, value in self.identifiers.get(name, {}).items():
                try:
                    check_constructor_binding(value)
                except Unsupported as problem:
                    raise Unsupported(f"{path}.{slot}: {problem}") from problem
            if t.import_state and not state_available:
                raise Unsupported(f"{path}: missing state export")
            if t.needs_values and not values_available:
                raise Unsupported(
                    f"{path}: current and next_value must resolve in the enclosing setter"
                )
            if t.authored:
                for mapping, expected in (
                    (self.identifiers, SETTER_NAMES),
                    (self.bindings, SLOT_NAMES),
                ):
                    for slot, value in mapping.get(name, {}).items():
                        if slot in expected and value != expected[slot]:
                            raise Unsupported(
                                f"{path}.{slot}: wrong declaration binding {value!r}"
                            )
            if piece.issues:
                raise Unsupported(f"{path}: {piece.issues}")
            if t.authored and closing:
                if (
                    not SETTER_NAMES.keys() <= self.identifiers.get(name, {}).keys()
                    or not SLOT_NAMES.keys() <= self.bindings.get(name, {}).keys()
                ):
                    raise ValueError(f"{path}: missing field or slot binding")
            if name != self.root and any(
                isinstance(n, ast.FunctionDef) for n in ast.parse(piece.source).body
            ):
                raise Unsupported(
                    f"{path}: inserted definition does not execute its body"
                )
            args = []
            for key in t.keys:
                # A use is dead only under a locally replaced fallback.
                # An arbitrary numeral instantiates an erased argument.
                if all(
                    any(self.children(name, h) for h in path_to_use)
                    for path_to_use in t.key_uses[key]
                ):
                    args.append("0")
                    continue
                supplied = self.bindings.get(name, {})
                if key in supplied:
                    value = supplied[key]
                    if type(value) is not int or value < 0:
                        raise Unsupported(f"{path}.{key}: expected natural index")
                    args.append(str(value))
                else:
                    if closing:
                        raise ValueError(f"{path}.{key}: unbound")
                    p = f"index_{occurrence}_{key}"
                    params[p], paths[p] = "Nat", f"{path}.{key}"
                    args.append(p)
            for site in t.sites.values():
                here = f"{path}.{site.name}@{site.line}:{site.column}"
                if any(self.children(name, a) for a in site.ancestors):
                    # Dead argument. 'discard' proves independence of its value.
                    args.append("none" if site.default else "fail")
                    continue
                children = self.children(name, site.name)
                if children:
                    blocks = [
                        visit(
                            e.child,
                            f"{here}[{e.occurrence}]/{e.child}",
                            f"{occurrence}_{e.occurrence}",
                            site.values_available or values_available,
                            t.export_state or t.import_state,
                        )
                        for e in children
                    ]
                    body = sequence(blocks)
                    args.append(f"(some {body})" if site.default else body)
                elif closing:
                    if not site.default:
                        raise ValueError(f"{here}: unresolved required block")
                    args.append("none")
                else:
                    p = f"fill_{occurrence}_{site.name}"
                    params[p], paths[p] = site.type, here
                    args.append(p)
            return "(" + " ".join([f"piece_{name}", *args]) + ")"

        return Application(visit(self.root, self.root, "root"), params, paths)

    def open_term(self):
        return self.application().expression

    def record(self):
        index = len(self.history)
        item = dict(
            tree=self.tree(), declarations=[f"def tree{index} : Tree := {self.tree()}"]
        )
        try:
            app = self.application()
            item.update(paths=app.paths, parameters=app.parameters)
            item["declarations"].append(app.declaration(f"stage{index}"))
        except Unsupported as e:
            item.update(unsupported=str(e))
            item["declarations"].append(f"def effects{index} := unknown tree{index}")
        for site in self.parts[self.root].piece.describe().holes:
            if (
                site.port.shape.is_parameter()
                and site.name.isascii()
                and site.name.isidentifier()
            ):
                parts = [
                    self.parts[e.child] for e in self.children(self.root, site.name)
                ]
                if all(p.is_signature_payload() for p in parts):
                    chunks = ", ".join("params_" + p.name for p in parts)
                    item["declarations"].append(
                        f"def signature_{index}_{site.name} := signature [{chunks}]"
                    )
        self.history.append(item)

    def lean(self):
        return "\n".join(
            [p.lean() for p in self.parts.values()]
            + [d for item in self.history for d in item["declarations"]]
        )

    def close(self):
        return ast.unparse(self.builder().to_executable_ast())

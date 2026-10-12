"""Closed native structural ABI validation and immutable registration inputs."""
from __future__ import annotations

import ast
from dataclasses import dataclass
import json

from astichi.artifacts.codec import SyntaxDecoder, SyntaxEncoder, ValueCodec, canonical_json, logical_origin, preflight_syntax
from astichi.artifacts.errors import CompiledTemplateBackendError, CompiledTemplateFormatError
from astichi.artifacts.validation import validate_structural_fields
from astichi.model.origin import CompileOrigin


@dataclass(frozen=True, slots=True)
class ArtifactTemplateBinding:
    """Owned canonical data; no live engine, AST, values or callbacks."""
    syntax: bytes
    package: bytes
    origin: CompileOrigin

    def register(self, module: object, engine: object) -> object:
        return module.register_template_artifact(engine, json.loads(self.syntax), json.loads(self.package),
            {"file_name": self.origin.file_name, "line_number": self.origin.line_number, "offset": self.origin.offset})

    def __deepcopy__(self, memo: dict[int, object]) -> ArtifactTemplateBinding:
        return self


def preflight_closed_rows(value: object) -> None:
    """Bound raw ABI graphs before catalog, keys, conversion or envelope walks."""
    from astichi.artifacts.schema import MAX_ARTIFACT_BYTES, MAX_SYNTAX_DEPTH, MAX_SEMANTIC_RECORDS
    pending = [(value, 0, False)]
    active: set[int] = set()
    count = 0
    size = 0
    while pending:
        current, depth, leaving = pending.pop()
        if depth > MAX_SYNTAX_DEPTH:
            raise CompiledTemplateFormatError("native ABI row depth exceeds 512")
        cls = type(current)
        if cls is dict or cls is list:
            if leaving:
                active.remove(id(current))
                continue
            if id(current) in active:
                raise CompiledTemplateFormatError("native ABI row cycle")
            count += len(current) + 1
            if count > MAX_SEMANTIC_RECORDS:
                raise CompiledTemplateFormatError("native ABI row count exceeds budget")
            active.add(id(current))
            pending.append((current, depth, True))
            if cls is dict:
                if any(type(key) is not str for key in current):
                    raise CompiledTemplateFormatError("native ABI keys require exact strings")
                children = [item for pair in current.items() for item in pair]
            else:
                children = current
            pending.extend((item, depth + 1, False) for item in children)
        elif cls is str:
            size += len(current.encode("utf-8", "surrogatepass"))
            if size > MAX_ARTIFACT_BYTES:
                raise CompiledTemplateFormatError("native ABI strings exceed 64 MiB")
        elif current is not None and cls not in (bool, int, float):
            raise CompiledTemplateFormatError("native ABI rows contain unsupported custom object")


def check_native_envelope(value: object, path: str) -> None:
    pending = [(value, path)]
    while pending:
        current, location = pending.pop()
        if type(current) is str and any(0xd800 <= ord(c) <= 0xdfff for c in current):
            raise CompiledTemplateBackendError(f"{location}: surrogate code points are unsupported by native Rust IR")
        if type(current) is dict:
            for key, item in current.items():
                pending.append((key, location + ".<key>"))
                pending.append((item, location + "." + str(key)))
        elif type(current) is list or type(current) is tuple:
            pending.extend((item, f"{location}[{index}]") for index, item in enumerate(current))


def validate_native_rows(syntax: object, package: object, origin: object) -> ast.Module:
    # Closed decoder/preflight rejects arbitrary hooks, cycles and expansion
    # before any Rust constructors or engine registration are reached.
    for rows in (syntax, package, origin):
        preflight_closed_rows(rows)
    decoded = SyntaxDecoder(syntax)
    tree = decoded.nodes[0]
    validate_structural_fields(tree)
    check_native_envelope(syntax, "syntax")
    check_native_envelope(package, "lower_package")
    check_native_envelope(origin, "semantic.origin")
    from astichi.lower_engine.package_v2 import normalize_package_snapshot
    normalize_package_snapshot(package)
    for index, node in enumerate(decoded.nodes):
        if type(node) is ast.Constant:
            pending = [(node.value, f"syntax.nodes[{index}].fields.value")]
            while pending:
                value, path = pending.pop()
                if type(value) is frozenset:
                    raise CompiledTemplateBackendError(f"{path}: frozenset Constant is unsupported by native Rust IR")
                if type(value) is tuple:
                    pending.extend((item, f"{path}[{i}]") for i, item in enumerate(value))
    if type(origin) is not dict or set(origin) != {"file_name", "line_number", "offset"}:
        raise CompiledTemplateFormatError("invalid native origin rows")
    logical_origin(origin["file_name"])
    if type(origin["line_number"]) is not int or not 1 <= origin["line_number"] <= 0xffffffff or type(origin["offset"]) is not int or origin["offset"] < 0:
        raise CompiledTemplateFormatError("invalid native origin location")
    from astichi.lower_engine.package_v2 import normalize_package_snapshot
    normalize_package_snapshot(package)
    return tree


def encode_attributes(node: ast.AST) -> str:
    from astichi.artifacts.codec import _node_values
    from astichi.artifacts.syntax_catalog import SINGLETON_NODE_TYPES
    fields, attrs = _node_values(node)
    scalars = {}
    for name, value in fields.items():
        values = value if type(value) is list else [value]
        if values and all(type(item) in SINGLETON_NODE_TYPES for item in values):
            scalars[name] = [ValueCodec(None).encode(_node_values(item)[1]) for item in values]
    return canonical_json({"node": ValueCodec(None).encode(attrs), "singletons": scalars}).decode()


def apply_attributes(node: ast.AST, encoded: str) -> None:
    data = json.loads(encoded)
    for name, value in ValueCodec(None).decode(data["node"]).items():
        setattr(node, name, value)
    for name, attributes in data["singletons"].items():
        current = getattr(node, name)
        values = current if type(current) is list else [current]
        if len(values) != len(attributes):
            raise CompiledTemplateFormatError("native singleton metadata cardinality mismatch")
        for item, encoded_attrs in zip(values, attributes, strict=True):
            for attr_name, value in ValueCodec(None).decode(encoded_attrs).items():
                setattr(item, attr_name, value)


def snapshots_match(actual: object, expected: object) -> bool:
    from astichi.lower_engine.package_v2 import normalize_package_snapshot
    return normalize_package_snapshot(actual) == normalize_package_snapshot(expected)


def external_literal_rows(value: object) -> dict[str, object]:
    from astichi.model.external_values import validate_external_value, value_to_ast
    validate_external_value(value)
    tree = ast.fix_missing_locations(ast.Module(body=[ast.Expr(value_to_ast(value))], type_ignores=[]))
    preflight_syntax(tree)
    return SyntaxEncoder(tree).snapshot()


def validate_expression_rows(syntax: object) -> ast.Module:
    preflight_closed_rows(syntax)
    decoded = SyntaxDecoder(syntax)
    tree = decoded.nodes[0]
    validate_structural_fields(tree)
    check_native_envelope(syntax, "syntax")
    if len(tree.body) != 1 or type(tree.body[0]) is not ast.Expr:
        raise CompiledTemplateFormatError("native structural literal requires one expression")
    return tree


def validate_package_correspondence(tree: ast.Module, package: object, origin: object) -> None:
    try:
        _validate_package_correspondence(tree, package, origin)
    except CompiledTemplateFormatError:
        raise
    except (TypeError, ValueError, KeyError, IndexError, AttributeError, OverflowError) as exc:
        raise CompiledTemplateFormatError("lower_package: invalid row/reference correspondence") from exc


def _validate_package_correspondence(tree: ast.Module, package: object, origin: object) -> None:
    """Validate operative package meaning while preserving authored diagnostic data."""
    from astichi.lower_engine.package_v2 import package_from_snapshot, normalize_package_snapshot
    from astichi.lower_engine.facade import register_inventory_template
    from astichi.frontend.api import _recognize_compile_markers
    from astichi.frontend.source_kind import ASTICHI_EMITTED_SOURCE
    from astichi.model.inventory import build_inventory
    model = package_from_snapshot(package)
    expected = normalize_package_snapshot(package)
    if not snapshots_match(model.snapshot(), package):
        raise CompiledTemplateFormatError("lower_package: unknown or noncanonical row fields")
    provenance = CompileOrigin(origin["file_name"], origin["line_number"], origin["offset"])
    markers, classification, demands, supplies = _recognize_compile_markers(tree=tree, origin=provenance,
        source_kind=ASTICHI_EMITTED_SOURCE, validated_keep_names=frozenset())
    inventory = build_inventory(tree, markers, demands, supplies)
    fresh = register_inventory_template(source="", tree=tree, origin=provenance, inventory=inventory,
                                       template_key=model.template_key)
    actual = normalize_package_snapshot(fresh.package_v2.snapshot())
    from astichi.lower_engine.package_correspondence import _signature
    # Normalize only producer-local marker references in a comparison copy.
    import json
    comparable_expected = json.loads(_signature(expected))
    comparable_actual = json.loads(_signature(actual))
    for section in ("scopes", "markers", "pyimport_markers", "managed_imports", "comment_markers", "ref_markers", "unroll_markers"):
        if comparable_expected[section] != comparable_actual[section]:
            raise CompiledTemplateFormatError(f"lower_package.{section}: module correspondence mismatch")
    def records(rows):
        locators = rows["locators"]
        return sorted((record["surface_key"], record["inventory_kind"], record["resource_name"],
            tuple(record["owner_path"]), locators[record["locator_id"]]["ast_path"],
            locators[record["locator_id"]]["role_key"], locators[record["locator_id"]]["materialization_anchor"],
            record["operation_key"], tuple(record["flags"])) for record in rows["records"])
    if records(expected) != records(actual):
        raise CompiledTemplateFormatError("lower_package.records: module/locator correspondence mismatch")
    if len(expected["locators"]) != len(actual["locators"]):
        raise CompiledTemplateFormatError("lower_package.locators: module locator count mismatch")
    for row in expected["locators"]:
        if row["parent_locator_id"] is not None:
            # Current package's canonical locators are direct module paths.
            raise CompiledTemplateFormatError("lower_package.locators: unsupported parent locator")
    # Validate the complete package, including intern tables and diagnostics;
    # matching operative sections alone must not admit unused appended entries.
    for section in comparable_expected:
        if comparable_expected[section] != comparable_actual[section]:
            raise CompiledTemplateFormatError(f"lower_package.{section}: complete module correspondence mismatch")

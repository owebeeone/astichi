"""Bounded structural syntax/semantic encoding; no source parsing or pickle."""

from __future__ import annotations

import ast
import base64
import json
from pathlib import PurePosixPath, PureWindowsPath
import re
import struct

from astichi.artifacts.errors import CompiledTemplateFormatError
from astichi.artifacts.schema import (
    CODECS_BY_TYPE, MAX_ARTIFACT_BYTES, MAX_SEMANTIC_RECORDS, MAX_SYNTAX_DEPTH,
    MAX_SYNTAX_NODES, SEMANTIC_CODECS, SEMANTIC_SINGLETONS, SINGLETON_NAMES,
)
from astichi.artifacts.syntax_catalog import (
    CODECS_BY_TYPE as SYNTAX_BY_TYPE, CODECS_BY_TYPE_ID, PORTABLE_DEFAULT_NODES,
    SINGLETON_NODE_TYPES, SYNTAX_CODECS,
)


def canonical_json(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("utf-8")


def logical_origin(value: str) -> None:
    if type(value) is not str or not value or "\x00" in value:
        raise CompiledTemplateFormatError("origin must be a nonempty logical path")
    if PurePosixPath(value).is_absolute() or PureWindowsPath(value).drive or value.startswith("\\"):
        raise CompiledTemplateFormatError("origin must be a virtual name or logical relative path")
    if ".." in PurePosixPath(value).parts or ".." in PureWindowsPath(value).parts:
        raise CompiledTemplateFormatError("origin logical path must not escape its resource root")
    if re.search(r" at 0x[0-9a-fA-F]+>", value):
        raise CompiledTemplateFormatError("origin logical path contains process-object identity")


def _node_values(node: ast.AST) -> tuple[dict[str, object], dict[str, object]]:
    codec = CODECS_BY_TYPE_ID.get(id(type(node)))
    if codec is None:
        raise CompiledTemplateFormatError("unsupported syntax node type")
    values = object.__getattribute__(node, "__dict__")
    allowed = set(codec.fields) | set(codec.attributes) | {
        "_astichi_src_file", "_astichi_scope_keep_names", "_astichi_defaulted_hole_parent"}
    if type(node) in PORTABLE_DEFAULT_NODES:
        allowed.add("default_value")
        if values.get("default_value") is not None:
            raise CompiledTemplateFormatError("meaningful type-parameter default is outside common v1 syntax")
    if set(values) - allowed:
        raise CompiledTemplateFormatError("unknown syntax attribute")
    field_values = {}
    for name in codec.fields:
        try:
            field_values[name] = object.__getattribute__(node, name)
        except AttributeError as exc:
            raise CompiledTemplateFormatError(f"missing syntax field {name}") from exc
    attrs = {name: value for name, value in values.items() if name not in codec.fields and name != "default_value"}
    for name in codec.attributes:
        if name in attrs:
            value = attrs[name]
            if value is not None and (type(value) is not int or value < (1 if "lineno" in name else 0)):
                raise CompiledTemplateFormatError(f"invalid syntax location {name}")
    if attrs.get("end_lineno") is not None and attrs.get("lineno") is not None:
        if attrs["end_lineno"] < attrs["lineno"]:
            raise CompiledTemplateFormatError("invalid syntax location range")
        if attrs["end_lineno"] == attrs["lineno"] and attrs.get("end_col_offset") is not None:
            if attrs["end_col_offset"] < attrs.get("col_offset", 0):
                raise CompiledTemplateFormatError("invalid syntax location range")
    if "_astichi_src_file" in attrs:
        logical_origin(attrs["_astichi_src_file"])
    return field_values, attrs


def preflight_syntax(root: ast.AST) -> tuple[ast.AST, ...]:
    """Reject cycles/alias expansion/custom hooks before cloning or recognition."""
    seen: set[int] = set()
    active: set[int] = set()
    nodes: list[ast.AST] = []
    scalar_bytes = 0
    stack = [(root, 0, False)]
    while stack:
        value, depth, leaving = stack.pop()
        if depth > MAX_SYNTAX_DEPTH:
            raise CompiledTemplateFormatError("syntax depth exceeds 512")
        cls = type(value)
        is_node = id(cls) in CODECS_BY_TYPE_ID
        if is_node or cls is list or cls is tuple or cls is frozenset:
            key = id(value)
            if leaving:
                active.remove(key)
                continue
            if key in active:
                raise CompiledTemplateFormatError("syntax cycle")
            if key in seen:
                if cls in SINGLETON_NODE_TYPES:
                    continue
                raise CompiledTemplateFormatError("shared non-singleton syntax reference")
            seen.add(key)
            active.add(key)
            stack.append((value, depth, True))
            if is_node:
                nodes.append(value)
                if len(nodes) > MAX_SYNTAX_NODES:
                    raise CompiledTemplateFormatError("syntax node count exceeds 100000")
                field_values, attrs = _node_values(value)
                children = list(field_values.values()) + list(attrs.values())
            else:
                if len(value) > MAX_SYNTAX_NODES:
                    raise CompiledTemplateFormatError("syntax container exceeds node budget")
                children = list(value)
            for child in reversed(children):
                stack.append((child, depth + 1, False))
        elif cls is str or cls is bytes:
            if len(value) > MAX_ARTIFACT_BYTES:
                raise CompiledTemplateFormatError("syntax scalar exceeds artifact byte limit")
            # Count every occurrence, including repeated immutable scalar
            # references. They expand in the wire representation even though
            # cloning the input string itself is cheap.
            scalar_bytes += len(value)
            if scalar_bytes > MAX_ARTIFACT_BYTES:
                raise CompiledTemplateFormatError("aggregate syntax scalar byte budget exceeded")
        elif not any(cls is typ for typ in (type(None), bool, int, float, complex)) and value is not Ellipsis:
            raise CompiledTemplateFormatError("unsupported syntax node or scalar type")
    return tuple(nodes)


class ValueCodec:
    """Closed values with syntax references and trusted semantic constructors."""

    def __init__(self, syntax: SyntaxEncoder | SyntaxDecoder) -> None:
        self.syntax = syntax
        self.records = 0
        self.active: set[int] = set()

    def _budget(self, depth: int) -> None:
        self.records += 1
        if self.records > MAX_SEMANTIC_RECORDS or depth > MAX_SYNTAX_DEPTH:
            raise CompiledTemplateFormatError("semantic record/depth limit exceeded")

    def encode(self, value: object, depth: int = 0) -> object:
        self._budget(depth)
        cls = type(value)
        if cls is type(None) or cls is bool or cls is str:
            return value
        if cls is int:
            from astichi.artifacts.scalars import integer_to_decimal
            return {"int": integer_to_decimal(value)}
        if cls is float:
            return {"float": struct.pack("!d", value).hex()}
        if cls is complex:
            return {"complex": struct.pack("!dd", value.real, value.imag).hex()}
        if cls is bytes:
            return {"bytes": base64.b64encode(value).decode("ascii")}
        if value is Ellipsis:
            return {"ellipsis": True}
        if id(cls) in CODECS_BY_TYPE_ID:
            return {"node": self.syntax.reference(value)}
        singleton = SINGLETON_NAMES.get(id(value))
        if singleton is not None:
            return {"singleton": singleton}
        if id(value) in self.active:
            raise CompiledTemplateFormatError("semantic cycle")
        self.active.add(id(value))
        try:
            if any(cls is typ for typ in (list, tuple, set, frozenset)):
                items = []
                for item in value:
                    items.append(self.encode(item, depth + 1))
                if cls in (set, frozenset):
                    items.sort(key=canonical_json)
                return {cls.__name__: items}
            if cls is dict:
                items = []
                for key, item in value.items():
                    items.append([self.encode(key, depth + 1), self.encode(item, depth + 1)])
                # Metadata maps have no insertion-order semantics; literals use
                # AST Dict fields and retain authored key order there.
                items.sort(key=lambda pair: canonical_json(pair[0]))
                return {"dict": items}
            entry = CODECS_BY_TYPE.get(id(cls))
            if entry is None:
                raise CompiledTemplateFormatError("unsupported semantic object type")
            name, codec = entry
            fields = {}
            for field in codec.field_names:
                fields[field] = self.encode(object.__getattribute__(value, field), depth + 1)
            return {"object": name, "fields": fields}
        finally:
            self.active.remove(id(value))

    def decode(self, value: object, depth: int = 0) -> object:
        self._budget(depth)
        if type(value) in (type(None), bool, str):
            return value
        if type(value) is not dict:
            raise CompiledTemplateFormatError("malformed typed value")
        if set(value) == {"object", "fields"}:
            codec = SEMANTIC_CODECS.get(value["object"])
            if codec is None or type(value["fields"]) is not dict or set(value["fields"]) != set(codec.field_names):
                raise CompiledTemplateFormatError("unknown semantic object/fields")
            decoded = {}
            for name, item in value["fields"].items():
                decoded[name] = self.decode(item, depth + 1)
            return codec.construct(decoded)
        if len(value) != 1:
            raise CompiledTemplateFormatError("unknown typed value fields")
        name, item = next(iter(value.items()))
        if name == "node":
            return self.syntax.reference(item)
        if name == "singleton":
            if type(item) is not str or item not in SEMANTIC_SINGLETONS:
                raise CompiledTemplateFormatError("unknown semantic singleton")
            return SEMANTIC_SINGLETONS[item]
        if name == "int" and type(item) is str:
            from astichi.artifacts.scalars import decimal_to_integer
            return decimal_to_integer(item)
        if name in ("float", "complex") and type(item) is str:
            try:
                parts = struct.unpack("!d" if name == "float" else "!dd", bytes.fromhex(item))
            except (ValueError, struct.error) as exc:
                raise CompiledTemplateFormatError("invalid float/complex encoding") from exc
            return parts[0] if name == "float" else complex(*parts)
        if name == "bytes" and type(item) is str:
            try:
                return base64.b64decode(item, validate=True)
            except ValueError as exc:
                raise CompiledTemplateFormatError("invalid bytes encoding") from exc
        if name == "ellipsis" and item is True:
            return Ellipsis
        if name in ("list", "tuple", "set", "frozenset", "dict") and type(item) is list:
            items = []
            if name == "dict":
                result = {}
                for pair in item:
                    if type(pair) is not list or len(pair) != 2:
                        raise CompiledTemplateFormatError("invalid map entry")
                    key = self.decode(pair[0], depth + 1)
                    if key in result:
                        raise CompiledTemplateFormatError("duplicate semantic map key")
                    result[key] = self.decode(pair[1], depth + 1)
                return result
            for child in item:
                items.append(self.decode(child, depth + 1))
            return {"list": list, "tuple": tuple, "set": set, "frozenset": frozenset}[name](items)
        raise CompiledTemplateFormatError("unknown typed scalar encoding")


class SyntaxEncoder:
    """Flat syntax graph with deterministic field-ordered node identities."""

    def __init__(self, tree: ast.Module) -> None:
        self.nodes: list[dict[str, object]] = []
        self.ids: dict[int, int] = {}
        self.singleton_ids: dict[tuple[type[ast.AST], bytes], int] = {}
        self.values = ValueCodec(self)
        self.reference(tree)

    def reference(self, node: ast.AST) -> int:
        if id(node) in self.ids:
            return self.ids[id(node)]
        ordered = preflight_syntax(node)
        new_nodes = []
        for current in ordered:
            if id(current) not in self.ids:
                singleton_key = None
                if type(current) in SINGLETON_NODE_TYPES:
                    _, attributes = _node_values(current)
                    singleton_key = (type(current), canonical_json(self.values.encode(attributes)))
                    existing = self.singleton_ids.get(singleton_key)
                    if existing is not None:
                        self.ids[id(current)] = existing
                        continue
                self.ids[id(current)] = len(self.nodes)
                if singleton_key is not None:
                    self.singleton_ids[singleton_key] = len(self.nodes)
                self.nodes.append({})
                new_nodes.append(current)
        if len(self.nodes) > MAX_SYNTAX_NODES:
            raise CompiledTemplateFormatError("syntax node count exceeds 100000")
        for current in new_nodes:
            fields, attrs = _node_values(current)
            self.nodes[self.ids[id(current)]] = {
                "id": self.ids[id(current)], "kind": type(current).__name__,
                "fields": {name: self.values.encode(value) for name, value in fields.items()},
                "attributes": {name: self.values.encode(value) for name, value in attrs.items()},
            }
        return self.ids[id(node)]

    def snapshot(self) -> dict[str, object]:
        return {"root": 0, "nodes": self.nodes}


class SyntaxDecoder:
    """Validate all syntax rows/references before allocating owned AST nodes."""

    def __init__(self, raw: object) -> None:
        if type(raw) is not dict or set(raw) != {"root", "nodes"} or type(raw["root"]) is not int or raw["root"] != 0:
            raise CompiledTemplateFormatError("invalid syntax graph fields/root")
        rows = raw["nodes"]
        if type(rows) is not list or not rows or len(rows) > MAX_SYNTAX_NODES:
            raise CompiledTemplateFormatError("syntax node count must be 1..100000")
        codecs = []
        for index, row in enumerate(rows):
            if type(row) is not dict or set(row) != {"id", "kind", "fields", "attributes"}:
                raise CompiledTemplateFormatError("invalid syntax node fields")
            if type(row["id"]) is not int or row["id"] != index:
                raise CompiledTemplateFormatError("duplicate or unordered syntax node id")
            codec = SYNTAX_CODECS.get(row["kind"])
            if codec is None:
                raise CompiledTemplateFormatError("unknown syntax node")
            if type(row["fields"]) is not dict or set(row["fields"]) != set(codec.fields):
                raise CompiledTemplateFormatError("unknown/missing syntax node fields")
            if type(row["attributes"]) is not dict:
                raise CompiledTemplateFormatError("invalid syntax attributes")
            codecs.append(codec)
        # Construct only shallow typed nodes. References do not recursively
        # expand payloads; preflight below catches alias/cycle attacks before
        # any cloning, marker recognition or semantic execution.
        self.nodes = [codec.node_type.__new__(codec.node_type) for codec in codecs]
        self.values = ValueCodec(self)
        for node, row, codec in zip(self.nodes, rows, codecs, strict=True):
            for name, value in row["fields"].items():
                setattr(node, name, self.values.decode(value))
            if codec.node_type in PORTABLE_DEFAULT_NODES and "default_value" in codec.adapted_fields():
                setattr(node, "default_value", None)
            for name, value in row["attributes"].items():
                setattr(node, name, self.values.decode(value))
        if type(self.nodes[0]) is not ast.Module:
            raise CompiledTemplateFormatError("syntax root must be a Module node")
        # Validate detached expression trees too: semantic references may own
        # payload expressions outside the authored module's direct traversal.
        checked: set[int] = set()
        for node in self.nodes:
            if id(node) not in checked:
                checked.update(id(item) for item in preflight_syntax(node))

    def reference(self, index: object) -> ast.AST:
        if type(index) is not int or not 0 <= index < len(self.nodes):
            raise CompiledTemplateFormatError("invalid syntax node reference")
        return self.nodes[index]


def read_json(data: bytes) -> object:
    if type(data) is not bytes or len(data) > MAX_ARTIFACT_BYTES:
        raise CompiledTemplateFormatError("artifact must be bytes within 64 MiB")
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise CompiledTemplateFormatError("duplicate JSON key")
            result[key] = value
        return result
    def invalid_number(value):
        raise CompiledTemplateFormatError("nonstandard JSON number")
    try:
        return json.loads(data, object_pairs_hook=unique, parse_constant=invalid_number)
    except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise CompiledTemplateFormatError("invalid artifact JSON/depth") from exc

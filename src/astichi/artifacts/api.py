"""Complete compiled build artifacts, distinct from source/provenance."""

from __future__ import annotations

import ast
from dataclasses import replace
import hashlib
import sys

from astichi.artifacts.codec import (
    SyntaxDecoder, SyntaxEncoder, ValueCodec, canonical_json, logical_origin,
    preflight_syntax, read_json,
)
from astichi.artifacts.errors import (
    CompiledTemplateError, CompiledTemplateFormatError,
    CompiledTemplateCompatibilityError,
)
from astichi.artifacts.policy import STRUCTURAL_POLICY
from astichi.artifacts.schema import (
    CODEC_REVISION, FORMAT, MAX_ARTIFACT_BYTES, SUPPORTED_MINORS,
    CompiledTemplateArtifact, CompiledTemplateInputs,
)
from astichi.frontend.source_kind import ASTICHI_EMITTED_SOURCE
from astichi.model import BasicComposable, Composable


_SEMANTIC_FIELDS = frozenset(("origin", "markers", "classification", "demand_ports",
    "supply_ports", "inventory", "keep_names", "arg_bindings", "source_kind"))
_BODY_FIELDS = frozenset(("format", "codec", "supported_minors", "producer_version",
    "surface_signature", "package_schema", "source_digest", "syntax_digest",
    "syntax", "semantic", "lower_package", "template_key"))


def _check_runtime() -> None:
    if sys.implementation.name != "cpython" or sys.version_info[:2] not in SUPPORTED_MINORS:
        raise CompiledTemplateCompatibilityError(
            "compiled-template v1 requires CPython 3.12/3.13/3.14; regenerate with the supported tuple")


def _signature() -> str:
    from astichi.lower_engine.catalog import current_surface_bundle_spec
    from astichi.lower_engine.engine import LowerEngine
    return LowerEngine().surface_registry.register_bundle(current_surface_bundle_spec()).bundle_signature


def _state(piece: BasicComposable, values: ValueCodec) -> dict[str, object]:
    inputs = piece._template_inputs
    return {
        "origin": values.encode(piece.origin), "markers": values.encode(piece.markers),
        "classification": values.encode(piece.classification),
        "demand_ports": values.encode(piece.demand_ports),
        "supply_ports": values.encode(piece.supply_ports), "inventory": values.encode(piece.inventory),
        "keep_names": sorted(piece.keep_names), "arg_bindings": [list(pair) for pair in piece.arg_bindings],
        "source_kind": values.encode(inputs.source_kind if inputs is not None else ASTICHI_EMITTED_SOURCE),
    }


def export_compiled_template(composable: Composable, /) -> bytes:
    """Export an unspecialized, unmaterialized complete template as canonical bytes."""
    _check_runtime()
    STRUCTURAL_POLICY.check_backend()
    if type(composable) is not BasicComposable:
        raise CompiledTemplateFormatError("export requires an exact BasicComposable")
    from astichi.model.origin import CompileOrigin
    from astichi.lower_engine.facade import LowerTemplateBinding
    from astichi.lower_engine.package_v2 import LowerTemplatePackageV2
    if type(composable.origin) is not CompileOrigin:
        raise CompiledTemplateFormatError("unsupported semantic origin type")
    if type(composable._already_materialized) is not bool or type(composable.bound_externals) is not frozenset:
        raise CompiledTemplateFormatError("unsupported template lifecycle state")
    if type(composable.keep_names) is not frozenset or any(type(name) is not str or not name.isidentifier() for name in composable.keep_names):
        raise CompiledTemplateFormatError("invalid semantic keep-name state")
    if type(composable.arg_bindings) is not tuple or any(
        type(pair) is not tuple or len(pair) != 2 or any(type(item) is not str or not item.isidentifier() for item in pair)
        for pair in composable.arg_bindings):
        raise CompiledTemplateFormatError("invalid semantic identifier state")
    inputs = composable._template_inputs
    if inputs is not None and type(inputs) is not CompiledTemplateInputs:
        raise CompiledTemplateFormatError("unsupported compile input context")
    if inputs is not None:
        if type(inputs.external_specializations) is not frozenset:
            raise CompiledTemplateFormatError("invalid external specialization state")
        if inputs.external_specializations:
            raise CompiledTemplateFormatError("externally specialized composition cannot be exported")
        from astichi.frontend.source_kind import AUTHORED_SOURCE
        if inputs.source_kind is not AUTHORED_SOURCE and inputs.source_kind is not ASTICHI_EMITTED_SOURCE:
            raise CompiledTemplateFormatError("unsupported compile source-kind context")
        if inputs.source_digest is not None and (type(inputs.source_digest) is not str or
                len(inputs.source_digest) != 64 or any(c not in "0123456789abcdef" for c in inputs.source_digest)):
            raise CompiledTemplateFormatError("invalid authored source digest")
    if composable._already_materialized or composable.bound_externals:
        raise CompiledTemplateFormatError("export requires an unmaterialized, externally unspecialized BasicComposable")
    logical_origin(composable.origin.file_name)
    binding = composable._lower_template
    if binding is not None and (type(binding) is not LowerTemplateBinding or type(binding.package_v2) is not LowerTemplatePackageV2):
        raise CompiledTemplateFormatError("unsupported lower-template binding/package")
    tree = composable._tree_for_emit_or_materialize()
    syntax = SyntaxEncoder(tree)
    values = ValueCodec(syntax)
    semantic = _state(composable, values)
    if binding is None:
        from astichi.lower_engine import register_inventory_template
        binding = register_inventory_template(source="", tree=tree, origin=composable.origin,
            inventory=composable.inventory, template_key="template:" + hashlib.sha256(canonical_json(syntax.snapshot())).hexdigest()[:16])
    # Closed-data preflight precedes package projection, whose owning methods
    # otherwise assume every internal row is a real row, never a custom object.
    ValueCodec(syntax).encode(object.__getattribute__(binding.package_v2, "__dict__"))
    package = binding.package_v2.snapshot()
    from astichi.lower_engine.package_v2 import normalize_package_snapshot
    package = normalize_package_snapshot(package)
    snapshot = syntax.snapshot()
    from astichi import __version__
    body = {
        "format": FORMAT, "codec": CODEC_REVISION,
        "supported_minors": [list(minor) for minor in SUPPORTED_MINORS], "producer_version": __version__,
        "surface_signature": binding.surface_bundle_signature, "package_schema": package["schema"],
        "source_digest": composable._template_inputs.source_digest if composable._template_inputs is not None else None,
        "syntax_digest": hashlib.sha256(canonical_json(snapshot)).hexdigest(),
        "syntax": snapshot, "semantic": semantic, "lower_package": package,
        "template_key": binding.template_key,
    }
    body_bytes = canonical_json(body)
    result = canonical_json({"body": body, "sha256": hashlib.sha256(body_bytes).hexdigest()})
    if len(result) > MAX_ARTIFACT_BYTES:
        raise CompiledTemplateFormatError("compiled artifact exceeds 64 MiB")
    return CompiledTemplateArtifact(result).to_bytes()


def load_compiled_template(artifact: bytes, /) -> Composable:
    """Load independently owned typed state on the selected structural backend."""
    _check_runtime()
    STRUCTURAL_POLICY.check_backend()
    try:
        return _load(artifact)
    except CompiledTemplateError:
        raise
    except (TypeError, ValueError, KeyError, AttributeError, OverflowError, RecursionError) as exc:
        raise CompiledTemplateFormatError("invalid compiled-template structural/semantic data; regenerate artifact") from exc


def _load(artifact: bytes) -> BasicComposable:
    raw = read_json(artifact)
    if type(raw) is not dict or set(raw) != {"body", "sha256"} or type(raw["body"]) is not dict:
        raise CompiledTemplateFormatError("invalid artifact envelope fields")
    body = raw["body"]
    if set(body) != _BODY_FIELDS:
        raise CompiledTemplateFormatError("unknown/missing artifact body fields")
    if body["format"] != FORMAT or type(body["codec"]) is not int or body["codec"] != CODEC_REVISION:
        raise CompiledTemplateCompatibilityError("unsupported artifact format/codec; regenerate with compatible Astichi")
    if type(body["producer_version"]) is not str or not body["producer_version"]:
        raise CompiledTemplateFormatError("producer provenance version must be a nonempty string")
    minors = body["supported_minors"]
    if type(minors) is not list or any(type(row) is not list or len(row) != 2 or
                                     any(type(part) is not int for part in row) for row in minors):
        raise CompiledTemplateFormatError("Python-minor adapter rows must contain exact integers")
    if body["supported_minors"] != [list(minor) for minor in SUPPORTED_MINORS]:
        raise CompiledTemplateCompatibilityError("incompatible artifact Python-minor adapter set")
    if raw["sha256"] != hashlib.sha256(canonical_json(body)).hexdigest():
        raise CompiledTemplateFormatError("artifact integrity digest mismatch")
    if body["surface_signature"] != _signature():
        raise CompiledTemplateCompatibilityError("artifact surface bundle mismatch; regenerate")
    if body["syntax_digest"] != hashlib.sha256(canonical_json(body["syntax"])).hexdigest():
        raise CompiledTemplateFormatError("syntax integrity digest mismatch")
    from astichi.lower_engine.package_v2 import SCHEMA, normalize_package_snapshot
    if body["package_schema"] != SCHEMA:
        raise CompiledTemplateCompatibilityError("artifact lower-package schema mismatch")
    package = normalize_package_snapshot(body["lower_package"])
    for name in ("template_key", "source_digest"):
        value = body[name]
        if name == "source_digest" and value is None:
            continue
        if name == "template_key" and type(value) is str and value.startswith("template:"):
            value = value.removeprefix("template:")
            valid_length = 16
        else:
            valid_length = 64 if name == "source_digest" else -1
        if type(value) is not str or len(value) != valid_length or any(c not in "0123456789abcdef" for c in value):
            raise CompiledTemplateFormatError(f"invalid {name}")
    syntax = SyntaxDecoder(body["syntax"])
    tree = syntax.nodes[0]
    from astichi.artifacts.validation import validate_structural_fields
    validate_structural_fields(tree)
    semantic = body["semantic"]
    if type(semantic) is not dict or set(semantic) != _SEMANTIC_FIELDS:
        raise CompiledTemplateFormatError("invalid semantic state fields")
    values = ValueCodec(syntax)
    state = {name: values.decode(semantic[name]) for name in _SEMANTIC_FIELDS
             if name not in ("arg_bindings", "keep_names")}
    from astichi.frontend.source_kind import SourceKind
    source_kind = state.pop("source_kind")
    if not isinstance(source_kind, SourceKind):
        raise CompiledTemplateFormatError("invalid semantic source kind")
    from astichi.frontend.api import _validate_keep_names
    if type(semantic["keep_names"]) is not list or type(semantic["arg_bindings"]) is not list:
        raise CompiledTemplateFormatError("invalid semantic binding/keep shape")
    keep_names = _validate_keep_names(semantic["keep_names"])
    bindings = []
    for pair in semantic["arg_bindings"]:
        if type(pair) is not list or len(pair) != 2 or any(type(v) is not str or not v.isidentifier() for v in pair):
            raise CompiledTemplateFormatError("invalid semantic identifier binding")
        bindings.append(tuple(pair))
    if sorted(set(bindings)) != bindings or len({pair[0] for pair in bindings}) != len(bindings):
        raise CompiledTemplateFormatError("duplicate/unsorted semantic identifier binding")
    from astichi.model.origin import CompileOrigin
    if type(state["origin"]) is not CompileOrigin:
        raise CompiledTemplateFormatError("invalid semantic origin")
    logical_origin(state["origin"].file_name)
    if type(state["origin"].line_number) is not int or state["origin"].line_number < 1 or type(state["origin"].offset) is not int or state["origin"].offset < 0:
        raise CompiledTemplateFormatError("invalid semantic origin location")
    piece = BasicComposable(tree=tree, **state, keep_names=keep_names, arg_bindings=tuple(bindings),
        _template_inputs=CompiledTemplateInputs(source_kind, body["source_digest"], STRUCTURAL_POLICY))
    _validate_semantics(piece)
    from astichi.lower_engine import register_inventory_template
    binding = register_inventory_template(source="", tree=tree, origin=piece.origin,
        inventory=piece.inventory, template_key=body["template_key"])
    from astichi.lower_engine.package_correspondence import packages_correspond
    if not packages_correspond(package, normalize_package_snapshot(binding.package_v2.snapshot())):
        raise CompiledTemplateFormatError("semantic lower-package correspondence mismatch")
    from astichi.lower_engine.facade import register_saved_package_template
    binding = register_saved_package_template(tree=tree, origin=piece.origin, package_snapshot=package)
    from astichi.lower_engine.native import select_lower_engine
    if select_lower_engine().selected_engine != "python":
        from astichi.lower_engine.facade import register_structural_native_binding
        binding = register_structural_native_binding(tree=tree, origin=piece.origin,
            inventory=piece.inventory, template_key=body["template_key"], package_snapshot=package)
    return replace(piece, _lower_template=binding)


def _validate_semantics(piece: BasicComposable) -> None:
    from astichi.frontend.api import _validate_authored_marker_surface
    from astichi.hygiene import analyze_names
    from astichi.lowering import recognize_markers
    from astichi.model.inventory import Inventory
    from astichi.model.ports import extract_demand_ports, extract_supply_ports
    from astichi.materialize.api import _filter_satisfied_demands
    _validate_authored_marker_surface(piece.tree, source_kind=piece._template_inputs.source_kind)
    derived_markers = recognize_markers(piece.tree)
    encoder = SyntaxEncoder(piece.tree)
    expected = ValueCodec(encoder).encode(derived_markers)
    actual = ValueCodec(encoder).encode(piece.markers)
    if expected != actual:
        raise CompiledTemplateFormatError("semantic marker correspondence mismatch")
    classification = analyze_names(piece, mode="permissive", preserved_names=piece.keep_names)
    if classification != piece.classification:
        raise CompiledTemplateFormatError("semantic classification correspondence mismatch")
    demands = extract_demand_ports(derived_markers, classification)
    if piece.demand_ports not in (demands, _filter_satisfied_demands(piece.tree, demands)):
        raise CompiledTemplateFormatError("semantic demand correspondence mismatch")
    if piece.supply_ports != extract_supply_ports(derived_markers):
        raise CompiledTemplateFormatError("semantic supply correspondence mismatch")
    if type(piece.inventory) is not Inventory:
        raise CompiledTemplateFormatError("semantic inventory type mismatch")
    # All inventory node references have already been rebound through the closed
    # syntax codec. The complete lower package is checked against that inventory
    # after structural registration, preserving graph-specific resource paths.
    for record in piece.inventory.records.values():
        if record.source_location is not None:
            logical_origin(record.source_location.file_name)

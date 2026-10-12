"""Closed semantic codecs and immutable artifact state."""

from __future__ import annotations

from dataclasses import dataclass, fields, is_dataclass

from astichi.asttools import shapes
from astichi.frontend import source_kind
from astichi.hygiene import api as hygiene
from astichi.lowering import call_argument_payloads, marker_contexts, markers
from astichi.lower_engine import package_v2
from astichi.model import descriptors, inventory, ports, semantics
from astichi.model.origin import CompileOrigin

from astichi.artifacts.policy import STRUCTURAL_POLICY, StructuralTemplatePolicy


@dataclass(frozen=True)
class CompiledTemplateInputs:
    """Compile context retained separately from emitted AST provenance."""

    source_kind: source_kind.SourceKind
    source_digest: str | None = None
    policy: StructuralTemplatePolicy | None = None
    external_specializations: frozenset[str] = frozenset()

    def check_backend(self) -> None:
        if self.policy is not None:
            self.policy.check_backend()


@dataclass(frozen=True)
class SemanticObjectCodec:
    """A trusted owning type and its exact, declared fields."""

    object_type: type
    field_names: tuple[str, ...]

    def construct(self, values: dict[str, object]) -> object:
        return self.object_type(**values)


# Enumerating trusted owning modules at import is not payload-directed import.
# Only their explicitly declared frozen data carriers and semantic singletons
# are registered; foreign classes/objects never participate in this catalog.
_MODULES = (shapes, source_kind, hygiene, call_argument_payloads, marker_contexts,
            markers, descriptors, inventory, ports, semantics, package_v2)
SEMANTIC_CODECS: dict[str, SemanticObjectCodec] = {}
SEMANTIC_SINGLETONS: dict[str, object] = {"structural-policy": STRUCTURAL_POLICY}
for _module in _MODULES:
    for _name, _value in vars(_module).items():
        if _name.startswith("_"):
            continue
        if isinstance(_value, (semantics.SemanticSingleton, shapes.MarkerShape, markers.MarkerSpec)):
            SEMANTIC_SINGLETONS[f"{_module.__name__}.{_name}"] = _value
        elif isinstance(_value, type) and _value.__module__ == _module.__name__:
            if is_dataclass(_value) and _value.__dataclass_params__.frozen:
                SEMANTIC_CODECS[f"{_module.__name__}.{_name}"] = SemanticObjectCodec(
                    _value, tuple(field.name for field in fields(_value)))
SEMANTIC_CODECS["astichi.model.origin.CompileOrigin"] = SemanticObjectCodec(
    CompileOrigin, ("file_name", "line_number", "offset"))
CODECS_BY_TYPE = {id(codec.object_type): (name, codec) for name, codec in SEMANTIC_CODECS.items()}
# Imported aliases refer to the same canonical singleton. Select the first
# sorted stable name, independent of module enumeration order.
SINGLETON_NAMES: dict[int, str] = {}
for _name in sorted(SEMANTIC_SINGLETONS):
    SINGLETON_NAMES.setdefault(id(SEMANTIC_SINGLETONS[_name]), _name)


@dataclass(frozen=True)
class CompiledTemplateArtifact:
    """Validated canonical bytes, with no writable canonical AST exposure."""

    canonical_bytes: bytes

    def to_bytes(self) -> bytes:
        return self.canonical_bytes


MAX_ARTIFACT_BYTES = 64 * 1024 * 1024
MAX_SYNTAX_NODES = 100_000
MAX_SEMANTIC_RECORDS = 100_000
MAX_SYNTAX_DEPTH = 512
FORMAT = "astichi.compiled-template.v1"
CODEC_REVISION = 1
SUPPORTED_MINORS = ((3, 12), (3, 13), (3, 14))

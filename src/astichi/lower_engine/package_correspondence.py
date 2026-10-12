"""Package correspondence preserves producer IDs while checking AST meaning."""
from __future__ import annotations

from astichi.artifacts.codec import canonical_json
from astichi.artifacts.errors import CompiledTemplateFormatError


def _indexed(rows: list[dict[str, object]], field: str, section: str) -> None:
    for index, row in enumerate(rows):
        if type(row.get(field)) is not int or row[field] != index:
            raise CompiledTemplateFormatError(f"lower_package.{section}[{index}].{field}: invalid row identity")


def _signature(package: dict[str, object]) -> bytes:
    """Canonicalize references for comparison only; never rewrite saved rows."""
    result = dict(package)
    markers = package["markers"]
    _indexed(markers, "marker_id", "markers")
    _indexed(markers, "source_order", "markers")
    marker_paths = [row["ast_path"] for row in markers]
    if len(marker_paths) != len(set(marker_paths)):
        raise CompiledTemplateFormatError("lower_package.markers: duplicate AST site")
    result["markers"] = sorted(
        ({key: value for key, value in row.items() if key not in ("marker_id", "source_order")}
         for row in markers), key=canonical_json)
    pyimports = package["pyimport_markers"]
    _indexed(pyimports, "pyimport_marker_id", "pyimport_markers")
    for section, identity in (("pyimport_markers", "pyimport_marker_id"),
                              ("comment_markers", "comment_marker_id"),
                              ("ref_markers", "ref_marker_id"),
                              ("unroll_markers", "unroll_marker_id")):
        rows = package[section]
        _indexed(rows, identity, section)
        normalized = []
        for index, row in enumerate(rows):
            marker = row.get("marker_id")
            if type(marker) is not int or not 0 <= marker < len(markers):
                raise CompiledTemplateFormatError(f"lower_package.{section}[{index}].marker_id: invalid reference")
            item = {key: value for key, value in row.items() if key != identity}
            item["marker_id"] = marker_paths[marker]
            normalized.append(item)
        result[section] = sorted(normalized, key=canonical_json)
    imports = []
    _indexed(package["managed_imports"], "managed_import_id", "managed_imports")
    for index, row in enumerate(package["managed_imports"]):
        reference = row.get("marker_id")
        if type(reference) is not int or not 0 <= reference < len(markers):
            raise CompiledTemplateFormatError(f"lower_package.managed_imports[{index}]: invalid marker reference")
        item = {key: value for key, value in row.items() if key != "managed_import_id"}
        item["marker_id"] = marker_paths[reference]
        imports.append(item)
    result["managed_imports"] = sorted(imports, key=canonical_json)
    # These intern tables can reflect producer visitation order; normalized rows
    # already carry their dereferenced values. Require the complete same set and
    # reject duplicate/unused additions through the complete signature comparison.
    for field in ("ast_path_table", "string_table"):
        values = package[field]
        if len(values) != len(set(values)):
            raise CompiledTemplateFormatError(f"lower_package.{field}: duplicate table entry")
        result[field] = sorted(values)
    return canonical_json(result)


def packages_correspond(expected: dict[str, object], actual: dict[str, object]) -> bool:
    """Verify all data after resolving producer-local marker references."""
    return _signature(expected) == _signature(actual)

"""Helpers for Python import-statement binding names."""

from __future__ import annotations

import ast


_IMPORT_HAS_IS_LAZY = "is_lazy" in ast.Import._fields
_IMPORT_FROM_HAS_IS_LAZY = "is_lazy" in ast.ImportFrom._fields


def new_import(names: list[ast.alias]) -> ast.Import:
    """Build an eager ``import`` statement shaped like ``ast.parse`` output.

    Python 3.15 added ``is_lazy`` (PEP 810), which ``ast.parse`` sets to ``0``
    for ordinary imports; leaving it unset breaks provenance round-trips.
    """
    if _IMPORT_HAS_IS_LAZY:
        return ast.Import(names=names, is_lazy=0)
    return ast.Import(names=names)


def new_import_from(
    module: str | None,
    names: list[ast.alias],
    level: int,
) -> ast.ImportFrom:
    """Build an eager ``from ... import`` statement shaped like ``ast.parse`` output."""
    if _IMPORT_FROM_HAS_IS_LAZY:
        return ast.ImportFrom(module=module, names=names, level=level, is_lazy=0)
    return ast.ImportFrom(module=module, names=names, level=level)


def import_alias_binding_name(
    alias: ast.alias,
    *,
    from_import: bool,
    include_star: bool = False,
) -> str | None:
    """Return the local name bound by one ordinary Python import alias."""
    if from_import:
        if alias.name == "*" and not include_star:
            return None
        return alias.asname or alias.name
    return alias.asname or alias.name.split(".")[0]


def import_statement_binding_names(
    node: ast.Import | ast.ImportFrom,
    *,
    include_star: bool = False,
) -> tuple[str, ...]:
    """Return the local binding names introduced by an import statement."""
    names: list[str] = []
    if isinstance(node, ast.Import):
        for alias in node.names:
            name = import_alias_binding_name(
                alias,
                from_import=False,
                include_star=include_star,
            )
            if name is not None:
                names.append(name)
        return tuple(names)
    for alias in node.names:
        name = import_alias_binding_name(
            alias,
            from_import=True,
            include_star=include_star,
        )
        if name is not None:
            names.append(name)
    return tuple(names)

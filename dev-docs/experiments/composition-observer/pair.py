"""Probe one earlier boundary, where a pair of value-form inputs is bound."""

from __future__ import annotations

import ast

from astichi.lowering.markers import boundary_explicit_bind_enabled
from astichi.materialize.api import _is_pass_call
from astichi.model.basic import BasicComposable

from observe import Observer, Occurrence


def _pair(piece: BasicComposable, *, resolved: bool) -> tuple[ast.Name, ast.Name]:
    # The ordinary public tree may be a placeholder on the native fast path.
    # Only allow a shape where marker positions unambiguously survive binding.
    tree = piece._tree_for_emit_or_materialize()
    match tree.body:
        case [
            ast.FunctionDef(
                name="fn", body=[ast.Return(value=ast.Tuple(elts=[left, right]))]
            ) as fn
        ]:
            if fn.decorator_list or any(
                isinstance(n, ast.arg) for n in ast.walk(fn.args)
            ):
                raise ValueError("expected a plain zero-argument function")
        case _:
            raise ValueError("expected two direct passes in one return")

    def argument(call: ast.expr) -> ast.Name:
        if (
            not isinstance(call, ast.Call)
            or not _is_pass_call(call)
            or len(call.args) != 1
            or not isinstance(call.args[0], ast.Name)
            or boundary_explicit_bind_enabled(call) != resolved
            or (not resolved and call.keywords)
        ):
            raise ValueError("missing direct pass evidence")
        return call.args[0]

    return argument(left), argument(right)


def observe_binding(
    piece: BasicComposable,
    mapping: dict[str, str],
    observer: Observer,
) -> BasicComposable:
    """Use actual bound marker operands, never the requested result, as evidence."""
    before = _pair(piece, resolved=False)
    # Detach even the raw operands from the producer before publishing them.
    operands = [ast.Name(id=n.id, ctx=ast.Load()) for n in before]
    terms = {
        node: Occurrence(i, node.id, None, None) for i, node in enumerate(operands)
    }
    body = ast.Return(value=ast.Tuple(elts=operands, ctx=ast.Load()))
    observer.define(0, ast.Module(body=[body], type_ignores=[]), terms)
    bound = piece.bind_identifier(mapping)
    after = _pair(bound, resolved=True)
    observer.resolve(
        {key: target.id for key, target in zip(terms.values(), after, strict=True)}
    )
    return bound

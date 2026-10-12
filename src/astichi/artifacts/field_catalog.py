"""Closed common field shapes, adapted from CPython AST definitions."""

from __future__ import annotations

import ast
from dataclasses import dataclass

from astichi.artifacts.errors import CompiledTemplateFormatError

@dataclass(frozen=True)
class FieldCodec:
    scalar_types: tuple[type, ...]
    list_items: FieldCodec | None = None

    def validate(self, value: object, path: str) -> None:
        if self.list_items is not None:
            if type(value) is not list:
                raise CompiledTemplateFormatError(f"invalid list field {path}")
            for item in value:
                self.list_items.validate(item, path)
        elif not any(isinstance(value, typ) if issubclass(typ, ast.AST) else type(value) is typ or typ is object for typ in self.scalar_types):
            raise CompiledTemplateFormatError(f"invalid field shape {path}")

FIELD_CODECS = {
    ast.Add: {},
    ast.And: {},
    ast.AnnAssign: {'target': FieldCodec((ast.expr,)), 'annotation': FieldCodec((ast.expr,)), 'value': FieldCodec((ast.expr, type(None))), 'simple': FieldCodec((int,))},
    ast.Assert: {'test': FieldCodec((ast.expr,)), 'msg': FieldCodec((ast.expr, type(None)))},
    ast.Assign: {'targets': FieldCodec((), FieldCodec((ast.expr,))), 'value': FieldCodec((ast.expr,)), 'type_comment': FieldCodec((str, type(None)))},
    ast.AsyncFor: {'target': FieldCodec((ast.expr,)), 'iter': FieldCodec((ast.expr,)), 'body': FieldCodec((), FieldCodec((ast.stmt,))), 'orelse': FieldCodec((), FieldCodec((ast.stmt,))), 'type_comment': FieldCodec((str, type(None)))},
    ast.AsyncFunctionDef: {'name': FieldCodec((str,)), 'args': FieldCodec((ast.arguments,)), 'body': FieldCodec((), FieldCodec((ast.stmt,))), 'decorator_list': FieldCodec((), FieldCodec((ast.expr,))), 'returns': FieldCodec((ast.expr, type(None))), 'type_comment': FieldCodec((str, type(None))), 'type_params': FieldCodec((), FieldCodec((ast.type_param,)))},
    ast.AsyncWith: {'items': FieldCodec((), FieldCodec((ast.withitem,))), 'body': FieldCodec((), FieldCodec((ast.stmt,))), 'type_comment': FieldCodec((str, type(None)))},
    ast.Attribute: {'value': FieldCodec((ast.expr,)), 'attr': FieldCodec((str,)), 'ctx': FieldCodec((ast.expr_context,))},
    ast.AugAssign: {'target': FieldCodec((ast.expr,)), 'op': FieldCodec((ast.operator,)), 'value': FieldCodec((ast.expr,))},
    ast.Await: {'value': FieldCodec((ast.expr,))},
    ast.BinOp: {'left': FieldCodec((ast.expr,)), 'op': FieldCodec((ast.operator,)), 'right': FieldCodec((ast.expr,))},
    ast.BitAnd: {},
    ast.BitOr: {},
    ast.BitXor: {},
    ast.BoolOp: {'op': FieldCodec((ast.boolop,)), 'values': FieldCodec((), FieldCodec((ast.expr,)))},
    ast.Break: {},
    ast.Call: {'func': FieldCodec((ast.expr,)), 'args': FieldCodec((), FieldCodec((ast.expr,))), 'keywords': FieldCodec((), FieldCodec((ast.keyword,)))},
    ast.ClassDef: {'name': FieldCodec((str,)), 'bases': FieldCodec((), FieldCodec((ast.expr,))), 'keywords': FieldCodec((), FieldCodec((ast.keyword,))), 'body': FieldCodec((), FieldCodec((ast.stmt,))), 'decorator_list': FieldCodec((), FieldCodec((ast.expr,))), 'type_params': FieldCodec((), FieldCodec((ast.type_param,)))},
    ast.Compare: {'left': FieldCodec((ast.expr,)), 'ops': FieldCodec((), FieldCodec((ast.cmpop,))), 'comparators': FieldCodec((), FieldCodec((ast.expr,)))},
    ast.Constant: {'value': FieldCodec((object,)), 'kind': FieldCodec((str, type(None)))},
    ast.Continue: {},
    ast.Del: {},
    ast.Delete: {'targets': FieldCodec((), FieldCodec((ast.expr,)))},
    # CPython's _field_types omits these two nullable-list element contracts:
    # None marks **mapping keys and required keyword-only parameter defaults.
    ast.Dict: {'keys': FieldCodec((), FieldCodec((ast.expr, type(None)))), 'values': FieldCodec((), FieldCodec((ast.expr,)))},
    ast.DictComp: {'key': FieldCodec((ast.expr,)), 'value': FieldCodec((ast.expr,)), 'generators': FieldCodec((), FieldCodec((ast.comprehension,)))},
    ast.Div: {},
    ast.Eq: {},
    ast.ExceptHandler: {'type': FieldCodec((ast.expr, type(None))), 'name': FieldCodec((str, type(None))), 'body': FieldCodec((), FieldCodec((ast.stmt,)))},
    ast.Expr: {'value': FieldCodec((ast.expr,))},
    ast.Expression: {'body': FieldCodec((ast.expr,))},
    ast.FloorDiv: {},
    ast.For: {'target': FieldCodec((ast.expr,)), 'iter': FieldCodec((ast.expr,)), 'body': FieldCodec((), FieldCodec((ast.stmt,))), 'orelse': FieldCodec((), FieldCodec((ast.stmt,))), 'type_comment': FieldCodec((str, type(None)))},
    ast.FormattedValue: {'value': FieldCodec((ast.expr,)), 'conversion': FieldCodec((int,)), 'format_spec': FieldCodec((ast.expr, type(None)))},
    ast.FunctionDef: {'name': FieldCodec((str,)), 'args': FieldCodec((ast.arguments,)), 'body': FieldCodec((), FieldCodec((ast.stmt,))), 'decorator_list': FieldCodec((), FieldCodec((ast.expr,))), 'returns': FieldCodec((ast.expr, type(None))), 'type_comment': FieldCodec((str, type(None))), 'type_params': FieldCodec((), FieldCodec((ast.type_param,)))},
    ast.FunctionType: {'argtypes': FieldCodec((), FieldCodec((ast.expr,))), 'returns': FieldCodec((ast.expr,))},
    ast.GeneratorExp: {'elt': FieldCodec((ast.expr,)), 'generators': FieldCodec((), FieldCodec((ast.comprehension,)))},
    ast.Global: {'names': FieldCodec((), FieldCodec((str,)))},
    ast.Gt: {},
    ast.GtE: {},
    ast.If: {'test': FieldCodec((ast.expr,)), 'body': FieldCodec((), FieldCodec((ast.stmt,))), 'orelse': FieldCodec((), FieldCodec((ast.stmt,)))},
    ast.IfExp: {'test': FieldCodec((ast.expr,)), 'body': FieldCodec((ast.expr,)), 'orelse': FieldCodec((ast.expr,))},
    ast.Import: {'names': FieldCodec((), FieldCodec((ast.alias,)))},
    ast.ImportFrom: {'module': FieldCodec((str, type(None))), 'names': FieldCodec((), FieldCodec((ast.alias,))), 'level': FieldCodec((int, type(None)))},
    ast.In: {},
    ast.Interactive: {'body': FieldCodec((), FieldCodec((ast.stmt,)))},
    ast.Invert: {},
    ast.Is: {},
    ast.IsNot: {},
    ast.JoinedStr: {'values': FieldCodec((), FieldCodec((ast.expr,)))},
    ast.LShift: {},
    ast.Lambda: {'args': FieldCodec((ast.arguments,)), 'body': FieldCodec((ast.expr,))},
    ast.List: {'elts': FieldCodec((), FieldCodec((ast.expr,))), 'ctx': FieldCodec((ast.expr_context,))},
    ast.ListComp: {'elt': FieldCodec((ast.expr,)), 'generators': FieldCodec((), FieldCodec((ast.comprehension,)))},
    ast.Load: {},
    ast.Lt: {},
    ast.LtE: {},
    ast.MatMult: {},
    ast.Match: {'subject': FieldCodec((ast.expr,)), 'cases': FieldCodec((), FieldCodec((ast.match_case,)))},
    ast.MatchAs: {'pattern': FieldCodec((ast.pattern, type(None))), 'name': FieldCodec((str, type(None)))},
    ast.MatchClass: {'cls': FieldCodec((ast.expr,)), 'patterns': FieldCodec((), FieldCodec((ast.pattern,))), 'kwd_attrs': FieldCodec((), FieldCodec((str,))), 'kwd_patterns': FieldCodec((), FieldCodec((ast.pattern,)))},
    ast.MatchMapping: {'keys': FieldCodec((), FieldCodec((ast.expr,))), 'patterns': FieldCodec((), FieldCodec((ast.pattern,))), 'rest': FieldCodec((str, type(None)))},
    ast.MatchOr: {'patterns': FieldCodec((), FieldCodec((ast.pattern,)))},
    ast.MatchSequence: {'patterns': FieldCodec((), FieldCodec((ast.pattern,)))},
    ast.MatchSingleton: {'value': FieldCodec((object,))},
    ast.MatchStar: {'name': FieldCodec((str, type(None)))},
    ast.MatchValue: {'value': FieldCodec((ast.expr,))},
    ast.Mod: {},
    ast.Module: {'body': FieldCodec((), FieldCodec((ast.stmt,))), 'type_ignores': FieldCodec((), FieldCodec((ast.type_ignore,)))},
    ast.Mult: {},
    ast.Name: {'id': FieldCodec((str,)), 'ctx': FieldCodec((ast.expr_context,))},
    ast.NamedExpr: {'target': FieldCodec((ast.expr,)), 'value': FieldCodec((ast.expr,))},
    ast.Nonlocal: {'names': FieldCodec((), FieldCodec((str,)))},
    ast.Not: {},
    ast.NotEq: {},
    ast.NotIn: {},
    ast.Or: {},
    ast.ParamSpec: {'name': FieldCodec((str,))},
    ast.Pass: {},
    ast.Pow: {},
    ast.RShift: {},
    ast.Raise: {'exc': FieldCodec((ast.expr, type(None))), 'cause': FieldCodec((ast.expr, type(None)))},
    ast.Return: {'value': FieldCodec((ast.expr, type(None)))},
    ast.Set: {'elts': FieldCodec((), FieldCodec((ast.expr,)))},
    ast.SetComp: {'elt': FieldCodec((ast.expr,)), 'generators': FieldCodec((), FieldCodec((ast.comprehension,)))},
    ast.Slice: {'lower': FieldCodec((ast.expr, type(None))), 'upper': FieldCodec((ast.expr, type(None))), 'step': FieldCodec((ast.expr, type(None)))},
    ast.Starred: {'value': FieldCodec((ast.expr,)), 'ctx': FieldCodec((ast.expr_context,))},
    ast.Store: {},
    ast.Sub: {},
    ast.Subscript: {'value': FieldCodec((ast.expr,)), 'slice': FieldCodec((ast.expr,)), 'ctx': FieldCodec((ast.expr_context,))},
    ast.Try: {'body': FieldCodec((), FieldCodec((ast.stmt,))), 'handlers': FieldCodec((), FieldCodec((ast.excepthandler,))), 'orelse': FieldCodec((), FieldCodec((ast.stmt,))), 'finalbody': FieldCodec((), FieldCodec((ast.stmt,)))},
    ast.TryStar: {'body': FieldCodec((), FieldCodec((ast.stmt,))), 'handlers': FieldCodec((), FieldCodec((ast.excepthandler,))), 'orelse': FieldCodec((), FieldCodec((ast.stmt,))), 'finalbody': FieldCodec((), FieldCodec((ast.stmt,)))},
    ast.Tuple: {'elts': FieldCodec((), FieldCodec((ast.expr,))), 'ctx': FieldCodec((ast.expr_context,))},
    ast.TypeAlias: {'name': FieldCodec((ast.expr,)), 'type_params': FieldCodec((), FieldCodec((ast.type_param,))), 'value': FieldCodec((ast.expr,))},
    ast.TypeIgnore: {'lineno': FieldCodec((int,)), 'tag': FieldCodec((str,))},
    ast.TypeVar: {'name': FieldCodec((str,)), 'bound': FieldCodec((ast.expr, type(None)))},
    ast.TypeVarTuple: {'name': FieldCodec((str,))},
    ast.UAdd: {},
    ast.USub: {},
    ast.UnaryOp: {'op': FieldCodec((ast.unaryop,)), 'operand': FieldCodec((ast.expr,))},
    ast.While: {'test': FieldCodec((ast.expr,)), 'body': FieldCodec((), FieldCodec((ast.stmt,))), 'orelse': FieldCodec((), FieldCodec((ast.stmt,)))},
    ast.With: {'items': FieldCodec((), FieldCodec((ast.withitem,))), 'body': FieldCodec((), FieldCodec((ast.stmt,))), 'type_comment': FieldCodec((str, type(None)))},
    ast.Yield: {'value': FieldCodec((ast.expr, type(None)))},
    ast.YieldFrom: {'value': FieldCodec((ast.expr,))},
    ast.alias: {'name': FieldCodec((str,)), 'asname': FieldCodec((str, type(None)))},
    ast.arg: {'arg': FieldCodec((str,)), 'annotation': FieldCodec((ast.expr, type(None))), 'type_comment': FieldCodec((str, type(None)))},
    ast.arguments: {'posonlyargs': FieldCodec((), FieldCodec((ast.arg,))), 'args': FieldCodec((), FieldCodec((ast.arg,))), 'vararg': FieldCodec((ast.arg, type(None))), 'kwonlyargs': FieldCodec((), FieldCodec((ast.arg,))), 'kw_defaults': FieldCodec((), FieldCodec((ast.expr, type(None)))), 'kwarg': FieldCodec((ast.arg, type(None))), 'defaults': FieldCodec((), FieldCodec((ast.expr,)))},
    ast.comprehension: {'target': FieldCodec((ast.expr,)), 'iter': FieldCodec((ast.expr,)), 'ifs': FieldCodec((), FieldCodec((ast.expr,))), 'is_async': FieldCodec((int,))},
    ast.keyword: {'arg': FieldCodec((str, type(None))), 'value': FieldCodec((ast.expr,))},
    ast.match_case: {'pattern': FieldCodec((ast.pattern,)), 'guard': FieldCodec((ast.expr, type(None))), 'body': FieldCodec((), FieldCodec((ast.stmt,)))},
    ast.type_ignore: {},
    ast.withitem: {'context_expr': FieldCodec((ast.expr,)), 'optional_vars': FieldCodec((ast.expr, type(None)))},
}

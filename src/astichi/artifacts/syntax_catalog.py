"""Closed common CPython 3.12–3.14 syntax catalog; no payload-directed imports."""

from __future__ import annotations

import ast
from dataclasses import dataclass

@dataclass(frozen=True)
class SyntaxNodeCodec:
    node_type: type[ast.AST]
    fields: tuple[str, ...]
    attributes: tuple[str, ...]

    def adapted_fields(self) -> tuple[str, ...]:
        return self.node_type._fields


SYNTAX_CODECS = {
    'Add': SyntaxNodeCodec(ast.Add, (), ()),
    'And': SyntaxNodeCodec(ast.And, (), ()),
    'AnnAssign': SyntaxNodeCodec(ast.AnnAssign, ('target', 'annotation', 'value', 'simple'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'Assert': SyntaxNodeCodec(ast.Assert, ('test', 'msg'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'Assign': SyntaxNodeCodec(ast.Assign, ('targets', 'value', 'type_comment'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'AsyncFor': SyntaxNodeCodec(ast.AsyncFor, ('target', 'iter', 'body', 'orelse', 'type_comment'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'AsyncFunctionDef': SyntaxNodeCodec(ast.AsyncFunctionDef, ('name', 'args', 'body', 'decorator_list', 'returns', 'type_comment', 'type_params'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'AsyncWith': SyntaxNodeCodec(ast.AsyncWith, ('items', 'body', 'type_comment'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'Attribute': SyntaxNodeCodec(ast.Attribute, ('value', 'attr', 'ctx'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'AugAssign': SyntaxNodeCodec(ast.AugAssign, ('target', 'op', 'value'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'Await': SyntaxNodeCodec(ast.Await, ('value',), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'BinOp': SyntaxNodeCodec(ast.BinOp, ('left', 'op', 'right'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'BitAnd': SyntaxNodeCodec(ast.BitAnd, (), ()),
    'BitOr': SyntaxNodeCodec(ast.BitOr, (), ()),
    'BitXor': SyntaxNodeCodec(ast.BitXor, (), ()),
    'BoolOp': SyntaxNodeCodec(ast.BoolOp, ('op', 'values'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'Break': SyntaxNodeCodec(ast.Break, (), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'Call': SyntaxNodeCodec(ast.Call, ('func', 'args', 'keywords'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'ClassDef': SyntaxNodeCodec(ast.ClassDef, ('name', 'bases', 'keywords', 'body', 'decorator_list', 'type_params'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'Compare': SyntaxNodeCodec(ast.Compare, ('left', 'ops', 'comparators'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'Constant': SyntaxNodeCodec(ast.Constant, ('value', 'kind'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'Continue': SyntaxNodeCodec(ast.Continue, (), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'Del': SyntaxNodeCodec(ast.Del, (), ()),
    'Delete': SyntaxNodeCodec(ast.Delete, ('targets',), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'Dict': SyntaxNodeCodec(ast.Dict, ('keys', 'values'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'DictComp': SyntaxNodeCodec(ast.DictComp, ('key', 'value', 'generators'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'Div': SyntaxNodeCodec(ast.Div, (), ()),
    'Eq': SyntaxNodeCodec(ast.Eq, (), ()),
    'ExceptHandler': SyntaxNodeCodec(ast.ExceptHandler, ('type', 'name', 'body'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'Expr': SyntaxNodeCodec(ast.Expr, ('value',), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'Expression': SyntaxNodeCodec(ast.Expression, ('body',), ()),
    'FloorDiv': SyntaxNodeCodec(ast.FloorDiv, (), ()),
    'For': SyntaxNodeCodec(ast.For, ('target', 'iter', 'body', 'orelse', 'type_comment'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'FormattedValue': SyntaxNodeCodec(ast.FormattedValue, ('value', 'conversion', 'format_spec'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'FunctionDef': SyntaxNodeCodec(ast.FunctionDef, ('name', 'args', 'body', 'decorator_list', 'returns', 'type_comment', 'type_params'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'FunctionType': SyntaxNodeCodec(ast.FunctionType, ('argtypes', 'returns'), ()),
    'GeneratorExp': SyntaxNodeCodec(ast.GeneratorExp, ('elt', 'generators'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'Global': SyntaxNodeCodec(ast.Global, ('names',), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'Gt': SyntaxNodeCodec(ast.Gt, (), ()),
    'GtE': SyntaxNodeCodec(ast.GtE, (), ()),
    'If': SyntaxNodeCodec(ast.If, ('test', 'body', 'orelse'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'IfExp': SyntaxNodeCodec(ast.IfExp, ('test', 'body', 'orelse'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'Import': SyntaxNodeCodec(ast.Import, ('names',), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'ImportFrom': SyntaxNodeCodec(ast.ImportFrom, ('module', 'names', 'level'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'In': SyntaxNodeCodec(ast.In, (), ()),
    'Interactive': SyntaxNodeCodec(ast.Interactive, ('body',), ()),
    'Invert': SyntaxNodeCodec(ast.Invert, (), ()),
    'Is': SyntaxNodeCodec(ast.Is, (), ()),
    'IsNot': SyntaxNodeCodec(ast.IsNot, (), ()),
    'JoinedStr': SyntaxNodeCodec(ast.JoinedStr, ('values',), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'LShift': SyntaxNodeCodec(ast.LShift, (), ()),
    'Lambda': SyntaxNodeCodec(ast.Lambda, ('args', 'body'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'List': SyntaxNodeCodec(ast.List, ('elts', 'ctx'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'ListComp': SyntaxNodeCodec(ast.ListComp, ('elt', 'generators'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'Load': SyntaxNodeCodec(ast.Load, (), ()),
    'Lt': SyntaxNodeCodec(ast.Lt, (), ()),
    'LtE': SyntaxNodeCodec(ast.LtE, (), ()),
    'MatMult': SyntaxNodeCodec(ast.MatMult, (), ()),
    'Match': SyntaxNodeCodec(ast.Match, ('subject', 'cases'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'MatchAs': SyntaxNodeCodec(ast.MatchAs, ('pattern', 'name'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'MatchClass': SyntaxNodeCodec(ast.MatchClass, ('cls', 'patterns', 'kwd_attrs', 'kwd_patterns'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'MatchMapping': SyntaxNodeCodec(ast.MatchMapping, ('keys', 'patterns', 'rest'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'MatchOr': SyntaxNodeCodec(ast.MatchOr, ('patterns',), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'MatchSequence': SyntaxNodeCodec(ast.MatchSequence, ('patterns',), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'MatchSingleton': SyntaxNodeCodec(ast.MatchSingleton, ('value',), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'MatchStar': SyntaxNodeCodec(ast.MatchStar, ('name',), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'MatchValue': SyntaxNodeCodec(ast.MatchValue, ('value',), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'Mod': SyntaxNodeCodec(ast.Mod, (), ()),
    'Module': SyntaxNodeCodec(ast.Module, ('body', 'type_ignores'), ()),
    'Mult': SyntaxNodeCodec(ast.Mult, (), ()),
    'Name': SyntaxNodeCodec(ast.Name, ('id', 'ctx'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'NamedExpr': SyntaxNodeCodec(ast.NamedExpr, ('target', 'value'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'Nonlocal': SyntaxNodeCodec(ast.Nonlocal, ('names',), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'Not': SyntaxNodeCodec(ast.Not, (), ()),
    'NotEq': SyntaxNodeCodec(ast.NotEq, (), ()),
    'NotIn': SyntaxNodeCodec(ast.NotIn, (), ()),
    'Or': SyntaxNodeCodec(ast.Or, (), ()),
    'ParamSpec': SyntaxNodeCodec(ast.ParamSpec, ('name',), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'Pass': SyntaxNodeCodec(ast.Pass, (), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'Pow': SyntaxNodeCodec(ast.Pow, (), ()),
    'RShift': SyntaxNodeCodec(ast.RShift, (), ()),
    'Raise': SyntaxNodeCodec(ast.Raise, ('exc', 'cause'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'Return': SyntaxNodeCodec(ast.Return, ('value',), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'Set': SyntaxNodeCodec(ast.Set, ('elts',), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'SetComp': SyntaxNodeCodec(ast.SetComp, ('elt', 'generators'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'Slice': SyntaxNodeCodec(ast.Slice, ('lower', 'upper', 'step'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'Starred': SyntaxNodeCodec(ast.Starred, ('value', 'ctx'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'Store': SyntaxNodeCodec(ast.Store, (), ()),
    'Sub': SyntaxNodeCodec(ast.Sub, (), ()),
    'Subscript': SyntaxNodeCodec(ast.Subscript, ('value', 'slice', 'ctx'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'Try': SyntaxNodeCodec(ast.Try, ('body', 'handlers', 'orelse', 'finalbody'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'TryStar': SyntaxNodeCodec(ast.TryStar, ('body', 'handlers', 'orelse', 'finalbody'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'Tuple': SyntaxNodeCodec(ast.Tuple, ('elts', 'ctx'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'TypeAlias': SyntaxNodeCodec(ast.TypeAlias, ('name', 'type_params', 'value'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'TypeIgnore': SyntaxNodeCodec(ast.TypeIgnore, ('lineno', 'tag'), ()),
    'TypeVar': SyntaxNodeCodec(ast.TypeVar, ('name', 'bound'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'TypeVarTuple': SyntaxNodeCodec(ast.TypeVarTuple, ('name',), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'UAdd': SyntaxNodeCodec(ast.UAdd, (), ()),
    'USub': SyntaxNodeCodec(ast.USub, (), ()),
    'UnaryOp': SyntaxNodeCodec(ast.UnaryOp, ('op', 'operand'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'While': SyntaxNodeCodec(ast.While, ('test', 'body', 'orelse'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'With': SyntaxNodeCodec(ast.With, ('items', 'body', 'type_comment'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'Yield': SyntaxNodeCodec(ast.Yield, ('value',), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'YieldFrom': SyntaxNodeCodec(ast.YieldFrom, ('value',), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'alias': SyntaxNodeCodec(ast.alias, ('name', 'asname'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'arg': SyntaxNodeCodec(ast.arg, ('arg', 'annotation', 'type_comment'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'arguments': SyntaxNodeCodec(ast.arguments, ('posonlyargs', 'args', 'vararg', 'kwonlyargs', 'kw_defaults', 'kwarg', 'defaults'), ()),
    'comprehension': SyntaxNodeCodec(ast.comprehension, ('target', 'iter', 'ifs', 'is_async'), ()),
    'keyword': SyntaxNodeCodec(ast.keyword, ('arg', 'value'), ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')),
    'match_case': SyntaxNodeCodec(ast.match_case, ('pattern', 'guard', 'body'), ()),
    'type_ignore': SyntaxNodeCodec(ast.type_ignore, (), ()),
    'withitem': SyntaxNodeCodec(ast.withitem, ('context_expr', 'optional_vars'), ()),
}

CODECS_BY_TYPE = {codec.node_type: codec for codec in SYNTAX_CODECS.values()}
CODECS_BY_TYPE_ID = {id(codec.node_type): codec for codec in SYNTAX_CODECS.values()}

SINGLETON_NODE_TYPES = frozenset(
    codec.node_type for codec in SYNTAX_CODECS.values()
    if not codec.fields and not codec.attributes
)

PORTABLE_DEFAULT_NODES = frozenset((ast.TypeVar, ast.ParamSpec, ast.TypeVarTuple))

"""Context-neutral field and expression-context validation for fragments."""

from __future__ import annotations

import ast
import keyword

from astichi.artifacts.codec import preflight_syntax, _node_values
from astichi.artifacts.errors import CompiledTemplateFormatError
from astichi.artifacts.field_catalog import FIELD_CODECS


def validate_structural_fields(tree: ast.Module) -> None:
    """Validate shapes without requiring fragments to be executable modules."""
    nodes = preflight_syntax(tree)
    for node in nodes:
        fields, _attrs = _node_values(node)
        for name, codec in FIELD_CODECS[type(node)].items():
            codec.validate(fields[name], f"{type(node).__name__}.{name}")
        if type(node) is ast.Constant:
            _validate_constant(node.value)
        _validate_identifiers(node)
        _validate_cardinality(node)
    _ContextValidator().visit(tree)


def _identifier(value: str | None) -> None:
    if value is not None and (not value.isidentifier() or keyword.iskeyword(value)):
        raise CompiledTemplateFormatError("invalid identifier field")


def _validate_cardinality(node: ast.AST) -> None:
    if type(node) is ast.Dict and len(node.keys) != len(node.values):
        raise CompiledTemplateFormatError("Dict field cardinality mismatch")
    if type(node) is ast.arguments:
        if len(node.kwonlyargs) != len(node.kw_defaults) or len(node.defaults) > len(node.posonlyargs) + len(node.args):
            raise CompiledTemplateFormatError("arguments field cardinality mismatch")
    if type(node) is ast.Compare and (not node.ops or len(node.ops) != len(node.comparators)):
        raise CompiledTemplateFormatError("Compare field cardinality mismatch")
    if type(node) is ast.MatchMapping and len(node.keys) != len(node.patterns):
        raise CompiledTemplateFormatError("MatchMapping field cardinality mismatch")
    if type(node) is ast.MatchClass:
        if len(node.kwd_attrs) != len(node.kwd_patterns):
            raise CompiledTemplateFormatError("MatchClass field cardinality mismatch")
        for name in node.kwd_attrs:
            _identifier(name)
    if type(node) in (ast.Import, ast.ImportFrom) and not node.names:
        raise CompiledTemplateFormatError("empty import names field")
    if type(node) is ast.ImportFrom and node.level < 0:
        raise CompiledTemplateFormatError("negative import level field")
    if type(node) is ast.comprehension and node.is_async not in (0, 1):
        raise CompiledTemplateFormatError("invalid comprehension is_async field")


def _validate_identifiers(node: ast.AST) -> None:
    if type(node) is ast.Name:
        _identifier(node.id)
    elif type(node) is ast.arg:
        _identifier(node.arg)
    elif type(node) is ast.Attribute:
        _identifier(node.attr)
    elif type(node) is ast.keyword:
        _identifier(node.arg)
    elif type(node) in (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef,
                        ast.ExceptHandler, ast.MatchAs, ast.MatchStar,
                        ast.TypeVar, ast.ParamSpec, ast.TypeVarTuple):
        _identifier(node.name)
    elif type(node) is ast.MatchMapping:
        _identifier(node.rest)
    elif type(node) in (ast.Global, ast.Nonlocal):
        for name in node.names:
            _identifier(name)
    elif type(node) is ast.alias:
        _identifier(node.asname)
        if node.name != "*":
            for part in node.name.split("."):
                _identifier(part)
    elif type(node) is ast.ImportFrom and node.module is not None:
        for part in node.module.split("."):
            _identifier(part)


def _validate_constant(value: object) -> None:
    pending = [value]
    while pending:
        current = pending.pop()
        if type(current) in (tuple, frozenset):
            pending.extend(current)
        elif type(current) not in (type(None), bool, int, float, complex, str, bytes) and current is not Ellipsis:
            raise CompiledTemplateFormatError("invalid Constant field value")


class _ContextValidator(ast.NodeVisitor):
    """Explicit assignment/deletion targets; enclosing control scope is deferred."""

    def _target(self, node: ast.expr, context: type[ast.expr_context]) -> None:
        if type(node) not in (ast.Name, ast.Attribute, ast.Subscript, ast.Starred, ast.Tuple, ast.List):
            raise CompiledTemplateFormatError("invalid assignment target field")
        if type(node.ctx) is not context:
            raise CompiledTemplateFormatError("invalid assignment target context")
        if type(node) in (ast.Tuple, ast.List):
            for item in node.elts:
                self._target(item, context)
        elif type(node) is ast.Starred:
            if context is ast.Del:
                raise CompiledTemplateFormatError("invalid deletion target context")
            self._target(node.value, context)
        elif type(node) is ast.Attribute:
            self.visit(node.value)
        elif type(node) is ast.Subscript:
            self.visit(node.value)
            self.visit(node.slice)

    def visit_Name(self, node: ast.Name) -> None:
        if type(node.ctx) is not ast.Load:
            raise CompiledTemplateFormatError("invalid expression context")

    def visit_Attribute(self, node: ast.Attribute) -> None:
        if type(node.ctx) is not ast.Load:
            raise CompiledTemplateFormatError("invalid expression context")
        self.visit(node.value)

    def visit_Subscript(self, node: ast.Subscript) -> None:
        if type(node.ctx) is not ast.Load:
            raise CompiledTemplateFormatError("invalid expression context")
        self.visit(node.value)
        self.visit(node.slice)

    def visit_Tuple(self, node: ast.Tuple) -> None:
        if type(node.ctx) is not ast.Load:
            raise CompiledTemplateFormatError("invalid expression context")
        for item in node.elts:
            self.visit(item)

    visit_List = visit_Tuple

    def visit_Starred(self, node: ast.Starred) -> None:
        if type(node.ctx) is not ast.Load:
            raise CompiledTemplateFormatError("invalid expression context")
        self.visit(node.value)

    def visit_Assign(self, node: ast.Assign) -> None:
        if not node.targets:
            raise CompiledTemplateFormatError("empty assignment targets field")
        for target in node.targets:
            self._target(target, ast.Store)
        self.visit(node.value)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        self._target(node.target, ast.Store)
        self.visit(node.annotation)
        if node.value is not None:
            self.visit(node.value)

    def visit_AugAssign(self, node: ast.AugAssign) -> None:
        self._target(node.target, ast.Store)
        self.visit(node.value)

    def visit_NamedExpr(self, node: ast.NamedExpr) -> None:
        if type(node.target) is not ast.Name:
            raise CompiledTemplateFormatError("invalid NamedExpr target field")
        self._target(node.target, ast.Store)
        self.visit(node.value)

    def visit_Delete(self, node: ast.Delete) -> None:
        for target in node.targets:
            self._target(target, ast.Del)

    def visit_For(self, node: ast.For) -> None:
        self._target(node.target, ast.Store)
        self.visit(node.iter)
        for item in (*node.body, *node.orelse):
            self.visit(item)

    visit_AsyncFor = visit_For

    def visit_comprehension(self, node: ast.comprehension) -> None:
        self._target(node.target, ast.Store)
        self.visit(node.iter)
        for item in node.ifs:
            self.visit(item)

    def visit_withitem(self, node: ast.withitem) -> None:
        self.visit(node.context_expr)
        if node.optional_vars is not None:
            self._target(node.optional_vars, ast.Store)

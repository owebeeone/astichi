"""Render final comment markers structurally, without parsing emitted source."""

from __future__ import annotations

import ast

from astichi.ast_provenance import astichi_source_file
from astichi.lowering.markers import COMMENT, is_call_to_marker


class _CommentUnparser(ast._Unparser):
    """Use the owning CPython renderer's indentation at the original AST site."""

    def visit_Expr(self, node: ast.Expr) -> None:
        if not is_call_to_marker(node.value, COMMENT):
            super().visit_Expr(node)
            return
        call = node.value
        assert isinstance(call, ast.Call)
        if len(call.args) != 1 or call.keywords:
            raise AssertionError("astichi_comment marker reached render with bad arity")
        argument = call.args[0]
        if not isinstance(argument, ast.Constant) or not isinstance(argument.value, str):
            raise AssertionError("astichi_comment marker reached render with non-string payload")
        source = astichi_source_file(call) or astichi_source_file(node) or "<astichi>"
        line = getattr(call, "lineno", None) or getattr(node, "lineno", 0) or 0
        payload = argument.value.replace("{__file__}", source).replace("{__line__}", str(line))
        payload = payload.replace("\r\n", "\n").replace("\r", "\n")
        for content in payload.split("\n"):
            self.fill("#" if content == "" else f"# {content}")


def emit_commented_tree(tree: ast.Module) -> str:
    """Return the ordinary unparse spelling with comments at original AST sites."""
    text = _CommentUnparser().visit(tree)
    return text if text.endswith("\n") else text + "\n"

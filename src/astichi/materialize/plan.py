"""One simultaneous identifier selection for either lowering engine."""

from __future__ import annotations

import ast
from dataclasses import dataclass

from astichi.identifier_supply import IdentifierSupply, Supplies
from astichi.materialize.bindings import TreePath, _walk


@dataclass(frozen=True, slots=True)
class Selection:
    source: str
    target: str


class IdentifierPlan:
    """Collect selected nodes on a private tree before changing any spelling.

    Nodes are the occurrence keys during selection. Paths are needed only
    for export to an observer. Equal text alone never selects a node.
    """

    def __init__(self, tree: ast.Module, requests: dict[str, str]) -> None:
        self.tree = tree
        self.requests = tuple(sorted(requests.items()))
        self._selected: dict[ast.Name | ast.arg, Selection] = {}
        self.inline: set[str] = set()

    def supplies(self) -> Supplies:
        return tuple(IdentifierSupply(key, name, key in self.inline) for key, name in self.requests)

    def select(self, node: ast.Name | ast.arg, target: str) -> None:
        if node in self._selected:
            if self._selected[node].target != target:
                raise ValueError("conflicting selections of one identifier")
            return
        self._selected[node] = Selection(
            node.id if isinstance(node, ast.Name) else node.arg, target
        )

    def apply(self) -> None:
        for node, selection in self._selected.items():
            if isinstance(node, ast.Name):
                node.id = selection.target
            else:
                node.arg = selection.target

    def occurrences(self) -> dict[TreePath, Selection]:
        result = {
            path: self._selected[node] for path, node in _walk(self.tree) if node in self._selected
        }
        if len(result) != len(self._selected):
            raise ValueError("lost or duplicated a selected identifier")
        return result

    def accepts(self, candidate: ast.Module) -> bool:
        # Include marker flags and non-name identifier surfaces as well.
        return ast.dump(self.tree) == ast.dump(candidate)


def select_name(plan: IdentifierPlan | None, node: ast.Name | ast.arg, target: str) -> None:
    """Legacy supplier wiring outside a plan mutates its own private tree."""
    if plan is not None:
        plan.select(node, target)
    elif isinstance(node, ast.Name):
        node.id = target
    else:
        node.arg = target

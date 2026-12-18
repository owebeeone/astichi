"""One simultaneous identifier selection for either lowering engine."""

from __future__ import annotations

import ast
from dataclasses import dataclass

from astichi.diagnostics import format_astichi_error
from astichi.identifier_supply import IdentifierSupply, Supplies
from astichi.lowering.markers import IMPORT, PASS, defaulted_block_hole_name, is_call_to_marker
from astichi.materialize.branches import Forward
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
        # Definition names, aliases and keyword labels live on their owner node.
        self.field_sites: dict[str, list[ast.AST]] = {}

    def _declaring(self) -> dict[str, list[ast.AST]]:
        # A request is justified by the actual marker operands / suffix slots.
        # Reads rewritten by an import do not themselves declare the import.
        declarations: set[ast.AST] = set()
        for node in ast.walk(self.tree):
            if (isinstance(node, ast.Call) and node.args
                    and (is_call_to_marker(node, PASS) or is_call_to_marker(node, IMPORT))):
                declarations.add(node.args[0])
        sites = {key: list(nodes) for key, nodes in self.field_sites.items()}
        for node, selected in self._selected.items():
            key = selected.source.removesuffix("__astichi_arg__")
            if node in declarations or key != selected.source:
                sites.setdefault(key, []).append(node)
        return sites

    def declarations(self) -> frozenset[TreePath]:
        """Paths of the occurrences that declare a request, for an observer."""
        declaring = {node for nodes in self._declaring().values() for node in nodes}
        return frozenset(path for path, node in _walk(self.tree) if node in declaring)

    def supplies(self) -> Supplies:
        guarded: set[ast.AST] = set()
        for node in ast.walk(self.tree):
            if defaulted_block_hole_name(node) is not None:
                guarded.update(ast.walk(node))
        sites = self._declaring()
        result = []
        for key, name in self.requests:
            sources = sites.get(key, [])
            if not sources:
                # Nothing was renamed, so nothing here can answer for the
                # request. Granting it anyway would supply inserted readers
                # from a declaration that does not exist.
                raise ValueError(
                    format_astichi_error(
                        "materialize",
                        f"cannot bind identifier `{key}`: no declaration accepts "
                        f"the binding to `{name}`",
                        hint="an `astichi_import(name, outer_bind=True)` inside a function "
                        "already reads the enclosing name; bind the piece that declares it",
                    )
                )
            conditional = any(n in guarded for n in sources)
            supply = IdentifierSupply(key, name, key in self.inline, conditional)
            if conditional:
                for node in sources:
                    node._astichi_offers = (*getattr(node, "_astichi_offers", ()), supply)
            result.append(supply)
        return tuple(result)

    def track_forwarding(self, before: ast.Module, supplies: Supplies) -> None:
        """Retain the input of a conditional step, including its marker flags."""
        active = {s.key: s for s in supplies}
        if not any(s.guarded for s in supplies) and not any(
            getattr(node, "_astichi_conditional", ()) for node in self._selected
        ):
            return
        originals = dict(_walk(before))
        for path, node in _walk(self.tree):
            if node not in self._selected:
                continue
            source = self._selected[node].source
            supply = active[source.removesuffix("__astichi_arg__")]
            previous = getattr(node, "_astichi_conditional", ())
            if not previous and not supply.guarded:
                continue
            keywords = None
            if path[-2:] == ("args", 0):
                call = originals[path[:-2]]
                if (isinstance(call, ast.Call)
                        and (is_call_to_marker(call, PASS) or is_call_to_marker(call, IMPORT))):
                    keywords = tuple(call.keywords)
            node._astichi_conditional = (*previous, Forward(supply, source, keywords))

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

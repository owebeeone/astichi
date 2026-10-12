"""Immutable read-only decisions for Rust-owned structural lowering."""
from __future__ import annotations

import ast
from dataclasses import dataclass
from types import MappingProxyType
from collections.abc import Mapping

from astichi.artifacts.codec import SyntaxEncoder, canonical_json


@dataclass(frozen=True)
class NativeNodeRef:
    workspace_id: int
    node_id: int


@dataclass(frozen=True)
class NativeSyntaxView:
    workspace_id: int
    generation: int
    tree: ast.Module
    _addresses: Mapping[int, NativeNodeRef]

    @classmethod
    def from_projection(cls, workspace: object, tree: ast.Module,
                        addresses: tuple[tuple[ast.AST, int], ...]) -> NativeSyntaxView:
        return cls(workspace.workspace_id, workspace.generation, tree,
                   MappingProxyType({id(node): NativeNodeRef(workspace.workspace_id, key)
                                     for node, key in addresses}))

    def key(self, node: ast.AST) -> NativeNodeRef:
        return self._addresses[id(node)]

    def fingerprint(self) -> bytes:
        return canonical_json(SyntaxEncoder(self.tree).snapshot())


@dataclass(frozen=True)
class RenameField:
    node: NativeNodeRef
    kind: str
    field: str
    expected: str
    replacement: str

    def row(self) -> tuple[int, int, str, str, str, str]:
        if type(self.node) is not NativeNodeRef:
            raise ValueError("invalid native node reference")
        if type(self.node.workspace_id) is not int or type(self.node.node_id) is not int:
            raise ValueError("invalid native node identity")
        values = (self.kind, self.field, self.expected, self.replacement)
        if any(type(value) is not str for value in values):
            raise ValueError("native name rewrite fields must be exact strings")
        return (self.node.workspace_id, self.node.node_id, *values)


@dataclass(frozen=True)
class NativeLoweringPlan:
    workspace_id: int
    generation: int
    actions: tuple[RenameField, ...]

    def apply(self, module: object, engine: object, workspace: object) -> None:
        if type(self.workspace_id) is not int or type(self.generation) is not int:
            raise ValueError("invalid native plan identity/generation")
        if type(self.actions) is not tuple or len(self.actions) > 100_000:
            raise ValueError("native action budget or shape violation")
        if any(type(action) is not RenameField for action in self.actions):
            raise ValueError("invalid native name rewrite action")
        rows = tuple(action.row() for action in self.actions)
        module.apply_structural_names(engine, workspace, self.workspace_id, self.generation, rows)


def scope_collision_plan(view: NativeSyntaxView, analysis: object) -> NativeLoweringPlan:
    """Bind shared lexical decisions to this exact native syntax projection."""
    from astichi.hygiene.plan import plan_scope_collisions
    before = view.fingerprint()
    occurrences = {occurrence.ordinal: occurrence for occurrence in analysis.occurrences}
    actions: list[RenameField] = []
    for decision in plan_scope_collisions(analysis):
        if decision.raw_name == decision.emitted_name:
            continue
        node = occurrences[decision.ordinal].node
        if isinstance(node, ast.Name):
            actions.append(RenameField(view.key(node), "Name", "id", node.id, decision.emitted_name))
        elif isinstance(node, ast.arg):
            actions.append(RenameField(view.key(node), "arg", "arg", node.arg, decision.emitted_name))
    if view.fingerprint() != before:
        raise ValueError("read-only lexical planning mutated its syntax projection")
    return NativeLoweringPlan(view.workspace_id, view.generation, tuple(actions))

"""Typed record projections from a composable. No dependency on a YIDL schema."""

from __future__ import annotations

import ast
from dataclasses import dataclass
import json

from walk_effects import Walk
from translate import Unsupported, identifier


@dataclass(frozen=True)
class Sort:
    target: str
    collection: str
    attribute: str

    @classmethod
    def parse(cls, node: ast.stmt) -> Sort | None:
        match node:
            case ast.Assign(
                targets=[ast.Name(id=target)],
                value=ast.Call(
                    func=ast.Name(id="sorted"),
                    args=[
                        ast.Call(
                            func=ast.Attribute(
                                value=ast.Name(id="ctx"), attr="records"
                            ),
                            args=[ast.Name(id=collection)],
                            keywords=[],
                        )
                    ],
                    keywords=[
                        ast.keyword(
                            arg="key",
                            value=ast.Lambda(
                                args=arguments,
                                body=ast.Attribute(
                                    value=ast.Name(id=row), attr=attribute
                                ),
                            ),
                        )
                    ],
                ),
            ):
                if ast.unparse(arguments) != row:
                    return None
                return cls(target, collection, attribute)
        return None

    def term(self) -> str:
        collection = json.dumps(self.collection, ensure_ascii=False)
        key = json.dumps(self.attribute, ensure_ascii=False)
        return f"(ctx {collection}).mergeSort (fun a b => decide (a {key} ≤ b {key}))"


@dataclass(frozen=True)
class Records:
    """Initial ordered reads and an optional independent graph traversal.

    Row projections model total, nonnegative ranking attributes. The traversal
    takes a graph explicitly. No inference about intervening Python is made.
    """

    name: str
    sorts: tuple[Sort, ...]
    remaining: tuple[ast.stmt, ...]
    walk: Walk | None
    limitation: str | None

    @classmethod
    def inspect(cls, name: str, tree: ast.Module) -> Records | None:
        sorts = []
        assigned = set()
        for node in tree.body:
            query = Sort.parse(node)
            if query is None:
                break
            if (
                query.target in {"ctx", "sorted", query.collection}
                or query.target in assigned
                or query.collection in assigned
            ):
                return None
            sorts.append(query)
            assigned.add(query.target)
        if not sorts:
            return None
        remaining = tuple(tree.body[len(sorts) :])
        try:
            walk = Walk.find(remaining)
        except Unsupported as exc:
            return cls(name, tuple(sorts), remaining, None, str(exc))
        return cls(name, tuple(sorts), remaining, walk, None)

    def lean(self) -> str:
        # A projection is distinct from the scalar Block interface. Bind outputs
        # through a fresh environment, with no Lean identifier copied from a row.
        lines = [
            f"namespace {identifier(self.name)}",
            "abbrev Row := String → Nat",
            "abbrev Records := String → List Row",
            "def inputs (ctx : Records) : Records := fun name =>",
        ]
        for query in self.sorts:
            target = json.dumps(query.target, ensure_ascii=False)
            lines.append(f"  if name = {target} then {query.term()} else")
        lines.append("  []")
        if self.walk:
            lines.append(self.walk.lean())
        lines.append(f"end {self.name}")
        return "\n".join(lines)

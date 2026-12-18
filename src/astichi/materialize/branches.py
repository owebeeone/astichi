"""Resolve conditional forwarding on the physical, still unflattened tree."""

from __future__ import annotations

import ast
from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass
from typing import TYPE_CHECKING

from astichi.identifier_supply import IdentifierSupply, shell_supplies
from astichi.lowering.markers import defaulted_block_hole_name
from astichi.materialize.bindings import TreePath
from astichi.path_resolution import extract_block_insert_shell

if TYPE_CHECKING:
    from astichi.observation import Observation


def replacements(body: list[ast.stmt]) -> dict[str, tuple[ast.stmt, ...]]:
    """Only an insert in the very same suite can displace a default."""
    result: dict[str, list[ast.stmt]] = defaultdict(list)
    for stmt in body:
        shell = extract_block_insert_shell(stmt, phase="materialize")
        if shell is not None:
            result[shell.target_name].append(stmt)
    return {key: tuple(items) for key, items in result.items()}


@dataclass(frozen=True, slots=True)
class Forward:
    """Enough to retract one tentative edge when its parent loses its source."""

    supply: IdentifierSupply
    source: str
    keywords: tuple[ast.keyword, ...] | None


@dataclass(frozen=True, slots=True)
class Branch:
    node: ast.AST
    path: TreePath
    key: str
    overrides: tuple[ast.stmt, ...]
    parents: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class Site:
    node: ast.AST
    path: TreePath
    guards: tuple[int, ...]
    owners: dict[IdentifierSupply, TreePath]
    parent: ast.AST | None

    def owner(self, supply: IdentifierSupply) -> TreePath:
        return self.owners.get(supply, ())


class Selection:
    """One inventory of sites, including dormant ones, before branch erasure."""

    def __init__(self, tree: ast.Module) -> None:
        self.branches: list[Branch] = []
        self.sites = list(self._walk(tree, (), (), {}, None, {}))
        self.replaced = {i for i, gate in enumerate(self.branches) if gate.overrides}
        self.sources: dict[tuple[TreePath, IdentifierSupply], list[Site]] = defaultdict(list)
        for site in self.sites:
            for supply in getattr(site.node, "_astichi_offers", ()):
                self.sources[site.owner(supply), supply].append(site)

    def _walk(
        self,
        node: ast.AST,
        path: TreePath,
        guards: tuple[int, ...],
        owners: dict[IdentifierSupply, TreePath],
        parent: ast.AST | None,
        inserts: dict[str, tuple[ast.stmt, ...]],
    ) -> Iterator[Site]:
        if supplies := shell_supplies(node):
            owners = owners | dict.fromkeys(supplies, path)
        if isinstance(node, (ast.Name, ast.arg)):
            yield Site(node, path, guards, owners, parent)
        body_guards = guards
        name = defaulted_block_hole_name(node)
        if name is not None:
            body_guards = (*guards, len(self.branches))
            self.branches.append(Branch(node, path, name, inserts.get(name, ()), guards))
        for field, value in ast.iter_fields(node):
            if isinstance(value, ast.AST):
                yield from self._walk(value, (*path, field), guards, owners, node, {})
            elif isinstance(value, list) and value:
                siblings = replacements(value) if isinstance(value[0], ast.stmt) else {}
                for i, child in enumerate(value):
                    if isinstance(child, ast.AST):
                        yield from self._walk(
                            child, (*path, field, i), body_guards if field == "body" else guards,
                            owners, node, siblings,
                        )

    def live(self, site: Site) -> bool:
        return self.replaced.isdisjoint(site.guards)

    def settle(self, observer: Observation | None) -> None:
        """Cut an invalid suffix once. A saved reader can outlive a default."""
        for site in self.sites:
            node = site.node
            steps: tuple[Forward, ...] = getattr(node, "_astichi_conditional", ())
            for index, step in enumerate(steps):
                if not step.supply.guarded:
                    continue
                offers = self.sources[site.owner(step.supply), step.supply]
                if not offers:
                    raise ValueError(f"lost conditional source for {step.supply.key!r}")
                if any(self.live(source) for source in offers):
                    continue
                if isinstance(node, ast.Name):
                    node.id = step.source
                elif isinstance(node, ast.arg):
                    node.arg = step.source
                if step.keywords is not None:
                    if not isinstance(site.parent, ast.Call):
                        raise ValueError("lost marker for conditional forwarding")
                    site.parent.keywords = list(step.keywords)
                if observer is not None:
                    observer.retract(node, len(steps) - index)
                node._astichi_conditional = steps[:index]
                break

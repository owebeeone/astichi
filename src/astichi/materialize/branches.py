"""Resolve conditional forwarding on the physical, still unflattened tree."""

from __future__ import annotations

import ast
from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

from astichi.identifier_supply import IdentifierSupply, Supplies, shell_supplies
from astichi.asttools import clone_ast
from astichi.lowering.markers import defaulted_block_hole_name, set_boundary_explicit_bind_state
from astichi.materialize.bindings import TreePath
from astichi.path_resolution import extract_block_insert_shell

if TYPE_CHECKING:
    from astichi.observation import Observation, Origin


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
class Attempt:
    """An observed step on a reader and the physical use that offered it."""

    origin: Origin
    supply: IdentifierSupply


def reissue(
    tree: ast.AST, root: Supplies
) -> tuple[Supplies, dict[IdentifierSupply, IdentifierSupply]]:
    """Give one physical use of a piece its own copy of every request it holds.

    A bound piece can be registered more than once, and one use can enclose
    another. Each then owns its declarations and its own place among a
    reader's owners. Sharing inside the piece is kept, so a synthetic
    wrapper still carries the very request of its root.
    """
    issued: dict[IdentifierSupply, IdentifierSupply] = {}

    def use(supply: IdentifierSupply) -> IdentifierSupply:
        if supply not in issued:
            issued[supply] = replace(supply)
        return issued[supply]

    for node in ast.walk(tree):
        held = vars(node)
        for name in ("_astichi_supplies", "_astichi_offers"):
            if name in held:
                held[name] = tuple(use(s) for s in held[name])
        for name in ("_astichi_conditional", "_astichi_attempts"):
            if name in held:
                held[name] = tuple(replace(step, supply=use(step.supply)) for step in held[name])
    return tuple(use(s) for s in root), issued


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
        self.tree = tree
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
        if isinstance(node, (ast.Name, ast.arg)) or hasattr(node, "_astichi_offers"):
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
                self._resume(site, step, observer)
                break

    def _resume(self, site: Site, revoked: Forward, observer: Observation | None) -> None:
        """An enclosing owner may now see a different incoming key.

        Only a previously selected boundary resumes. Never rescan unrelated
        names or replay an earlier owner against its own output.
        """
        from astichi.materialize.plan import IdentifierPlan

        owner = site.owner(revoked.supply)
        ancestors = {path for path in site.owners.values()
                     if len(path) < len(owner) and owner[:len(path)] == path}
        node = site.node
        assert isinstance(node, (ast.Name, ast.arg))
        for path in sorted(ancestors, key=len, reverse=True):
            key = node.id if isinstance(node, ast.Name) else node.arg
            supplies = tuple(s for s, p in site.owners.items() if p == path and s.key == key)
            if not supplies:
                continue
            (supply,) = supplies
            active = True
            if supply.guarded:
                candidates = self.sources[path, supply]
                if not candidates:
                    raise ValueError(f"lost conditional source for {key!r}")
                active = any(self.live(source) for source in candidates)
            before = clone_ast(self.tree) if observer is not None else None
            previous = getattr(node, "_astichi_conditional", ())
            keywords = None
            if revoked.keywords is not None:
                assert isinstance(site.parent, ast.Call)
                keywords = tuple(site.parent.keywords)
                set_boundary_explicit_bind_state(site.parent)
            plan = IdentifierPlan(self.tree, {key: supply.target})
            plan.select(node, supply.target)
            plan.apply()
            if observer is not None:
                assert before is not None
                observer.forward(supplies, before, plan)
            if not active:
                if isinstance(node, ast.Name):
                    node.id = key
                else:
                    node.arg = key
                if keywords is not None:
                    site.parent.keywords = list(keywords)
                if observer is not None:
                    observer.retract(node, 1)
            elif supply.guarded or previous:
                node._astichi_conditional = (*previous, Forward(supply, key, keywords))

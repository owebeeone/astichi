"""Immutable requests carried by an owning piece and its addressable shells."""

from __future__ import annotations

import ast
from dataclasses import dataclass


@dataclass(frozen=True, slots=True, eq=False)
class IdentifierSupply:
    """Identity distinguishes equal requests made by different owners.

    A build issues its own copy to each physical use of a bound piece, so
    one piece nested inside itself has two owners. A copy made with the
    syntax tree still refers to the same use.
    """

    key: str
    target: str
    inline: bool = False
    guarded: bool = False

    def __deepcopy__(self, memo: dict) -> IdentifierSupply:
        # An immutable copy still refers to the same original request.
        return self


type Supplies = tuple[IdentifierSupply, ...]


def attach_supplies(shell: ast.AST, supplies: Supplies) -> None:
    if supplies:
        shell._astichi_supplies = supplies


def shell_supplies(shell: ast.AST) -> Supplies:
    return getattr(shell, "_astichi_supplies", ())

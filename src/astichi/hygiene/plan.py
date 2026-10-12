"""Shared read-only lexical collision decisions, independent of AST mutation."""
from __future__ import annotations

from dataclasses import dataclass
from itertools import count
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from astichi.hygiene.api import LexicalOccurrence, ScopeAnalysis


@dataclass(frozen=True)
class ScopeSpellingDecision:
    ordinal: int
    scope_serial: int
    raw_name: str
    emitted_name: str


def plan_scope_collisions(scope_analysis: ScopeAnalysis) -> tuple[ScopeSpellingDecision, ...]:
    """Compute existing trust/preservation tie-breaking without modifying nodes."""
    grouped: dict[tuple[str, int], list[LexicalOccurrence]] = {}
    for occurrence in scope_analysis.occurrences:
        grouped.setdefault(
            (occurrence.raw_name, occurrence.collision_domain), []
        ).append(occurrence)

    decisions: list[ScopeSpellingDecision] = []
    emitted_counter = count(1)
    for raw_name, domain in sorted(grouped):
        occurrences = sorted(grouped[(raw_name, domain)], key=lambda item: item.ordinal)
        by_scope: dict[int, list[LexicalOccurrence]] = {}
        for occurrence in occurrences:
            by_scope.setdefault(occurrence.scope_id.serial, []).append(occurrence)
        if len(by_scope) <= 1:
            continue
        ordered_scopes = sorted(
            by_scope.items(),
            key=lambda item: item[1][0].ordinal,
        )
        preserved_scopes = {
            scope_serial
            for scope_serial, scope_occurrences in ordered_scopes
            if any(
                occurrence.role.should_preserve_spelling()
                for occurrence in scope_occurrences
            )
        }
        is_trusted = raw_name in scope_analysis.trust_names
        if is_trusted:
            kept_scopes = preserved_scopes
        else:
            first_preserved = next(
                (
                    scope_serial
                    for scope_serial, _ in ordered_scopes
                    if scope_serial in preserved_scopes
                ),
                None,
            )
            keep_scope_serial = (
                first_preserved if first_preserved is not None else ordered_scopes[0][0]
            )
            kept_scopes = {keep_scope_serial}
        for scope_serial, scope_occurrences in ordered_scopes:
            emitted_name = raw_name
            if scope_serial not in kept_scopes:
                emitted_name = f"{raw_name}__astichi_scoped_{next(emitted_counter)}"
            for occurrence in scope_occurrences:
                decisions.append(ScopeSpellingDecision(occurrence.ordinal, scope_serial, raw_name, emitted_name))
    return tuple(decisions)


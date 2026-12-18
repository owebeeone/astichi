"""Run families of assemblies against Astichi, report and reduce differences.

Run ``python -m tests.reference.survey`` from the Astichi root for the
full report on the engine that ``ASTICHI_LOWER_ENGINE`` selects.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field, replace

from .evaluate import Invalid, OutsideScope, Outcome, evaluate
from .model import Add, Assembly, Function, Hole, If, Item, Piece, Register, Save
from .render import Unexpected, run


@dataclass(frozen=True)
class Difference:
    name: str
    assembly: Assembly
    expected: Outcome
    actual: Outcome | Unexpected

    @property
    def kind(self) -> tuple[str, str]:
        return type(self.expected).__name__, type(self.actual).__name__


@dataclass
class Report:
    generated: int = 0
    outside: int = 0
    agreed: Counter[str] = field(default_factory=Counter)
    differences: list[Difference] = field(default_factory=list)
    # Assemblies the rules call a mistake by the author, with what Astichi did.
    invalid: list[Difference] = field(default_factory=list)

    def lines(self) -> list[str]:
        checked = sum(self.agreed.values()) + len(self.differences)
        mistakes = Counter(type(d.actual).__name__ for d in self.invalid)
        out = [
            f"generated {self.generated}, outside the model {self.outside}, checked {checked}",
            f"invalid by the rules: {len(self.invalid)}"
            + "".join(f", Astichi {kind} {count}" for kind, count in sorted(mistakes.items())),
            "agreed: " + ", ".join(f"{kind} {count}" for kind, count in sorted(self.agreed.items())),
            f"differences: {len(self.differences)}",
        ]
        kinds = Counter(d.kind for d in self.differences)
        out += [f"  expected {e}, Astichi {a}: {count}" for (e, a), count in sorted(kinds.items())]
        return out


def compare(name: str, assembly: Assembly) -> Difference | Outcome | None:
    """A difference, the agreed outcome, or None when the model does not cover it."""
    try:
        expected = evaluate(assembly).outcome
    except OutsideScope:
        return None
    try:
        actual = run(assembly)
    except Exception as error:  # noqa: BLE001
        actual = Unexpected(f"{type(error).__name__}: {error}")
    return expected if actual == expected else Difference(name, assembly, expected, actual)


def survey(family: Iterable[tuple[str, Assembly]]) -> Report:
    report = Report()
    for name, assembly in family:
        report.generated += 1
        result = compare(name, assembly)
        if result is None:
            report.outside += 1
        elif isinstance(result, Difference) and isinstance(result.expected, Invalid):
            report.invalid.append(result)
        elif isinstance(result, Difference):
            report.differences.append(result)
        else:
            report.agreed[type(result).__name__] += 1
    return report


def _without_one_item(items: tuple[Item, ...]) -> Iterator[tuple[Item, ...]]:
    for index, item in enumerate(items):
        yield items[:index] + items[index + 1:]
        if isinstance(item, Function):
            for body in _without_one_item(item.body):
                yield (*items[:index], replace(item, body=body), *items[index + 1:])
        elif isinstance(item, If):
            for then in _without_one_item(item.then):
                yield (*items[:index], replace(item, then=then), *items[index + 1:])
        elif isinstance(item, Hole) and item.default:
            for suite in _without_one_item(item.default):
                if suite:
                    yield (*items[:index], replace(item, default=suite), *items[index + 1:])


def _smaller(assembly: Assembly) -> Iterator[Assembly]:
    """Assemblies with one action, one request or one item removed."""
    actions = assembly.actions
    for index, action in enumerate(actions):
        if isinstance(action, (Add, Save)):
            yield replace(assembly, actions=actions[:index] + actions[index + 1:])
        elif not any(isinstance(a, Add) and action.name in (a.source, *a.target) for a in actions):
            yield replace(assembly, actions=actions[:index] + actions[index + 1:])
    # Splice out an instance: what was inserted into it goes where it went.
    for index, action in enumerate(actions):
        if not isinstance(action, Add) or len(action.target) != 1:
            continue
        inner = [a for a in actions if isinstance(a, Add) and a.target == (action.source,)]
        if inner and sum(isinstance(a, Add) and a.source == action.source for a in actions) == 1:
            yield replace(assembly, actions=tuple(
                replace(a, target=action.target, hole=action.hole) if a in inner else a
                for a in actions
                if a is not action
                and not (isinstance(a, Register) and a.name == action.source)
            ))
    pieces = {id(a.piece): a.piece for a in actions if isinstance(a, Register)}
    for piece in pieces.values():
        candidates = [Piece(piece.items, piece.requests[:i] + piece.requests[i + 1:])
                      for i in range(len(piece.requests))]
        candidates += [Piece(items, piece.requests) for items in _without_one_item(piece.items)]
        for candidate in candidates:
            # Every register of this piece gets the same new piece, so sharing is kept.
            yield replace(assembly, actions=tuple(
                replace(a, piece=candidate) if isinstance(a, Register) and a.piece is piece else a
                for a in actions
            ))


def reduce(difference: Difference) -> Difference:
    """Shrink a failing assembly while the same kind of difference persists."""
    current = difference
    shrinking = True
    while shrinking:
        shrinking = False
        for candidate in _smaller(current.assembly):
            result = compare(current.name, candidate)
            if isinstance(result, Difference) and result.kind == difference.kind:
                current, shrinking = result, True
                break
    return current


def describe(assembly: Assembly) -> list[str]:
    """A replayable account of an assembly: its pieces as source, then its actions."""
    from .render import source

    out: list[str] = []
    names: dict[int, str] = {}
    for action in assembly.actions:
        if isinstance(action, Register):
            first = names.setdefault(id(action.piece), action.name)
            if first == action.name:
                text = source(action.piece).rstrip().replace("\n", "\n      ")
                requests = "".join(f".bind({dict(r)})" for r in action.piece.requests)
                out.append(f"  {action.name}: {text}{'  ' + requests if requests else ''}")
            else:
                out.append(f"  {action.name}: the same bound piece as {first}")
        elif isinstance(action, Add):
            extra = f" order {action.order}" if action.order else ""
            extra += f" arg_names {dict(action.request)}" if action.request else ""
            out.append(f"  {action.source} -> {'.'.join(action.target)}.{action.hole}{extra}")
        else:
            out.append(f"  save as {action.name}")
    out.append(f"  call with {assembly.arguments}")
    return out


def main() -> None:
    from . import families

    for title, family in (
        ("Family A, chains of renaming owners", ((n, a) for n, a, _ in families.chains())),
        ("Family B, a writer and a reader of one spelling", families.writers()),
        ("Family C, one request on nested defaults", families.defaults()),
    ):
        report = survey(family)
        print(title)
        for line in report.lines():
            print("  " + line)
        seen: set[tuple[str, str]] = set()
        for difference in report.differences:
            if difference.kind in seen:
                continue
            seen.add(difference.kind)
            smallest = reduce(difference)
            print(f"  smallest of its kind, from {difference.name!r}:")
            print(f"    rules give {smallest.expected}, Astichi gives {smallest.actual}")
            for line in describe(smallest.assembly):
                print("  " + line)


if __name__ == "__main__":
    main()

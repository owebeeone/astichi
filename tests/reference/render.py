"""Turn the facts into Astichi source and builder calls, and run the result.

This is the only side that imports Astichi. It must not influence what
the evaluator expects: every address and request is sent as written.
"""

from __future__ import annotations

import ast
import re
from collections.abc import Callable
from dataclasses import dataclass, field

import astichi
from astichi.lower_engine.native import requested_lower_engine

from .model import (
    Add,
    Assembly,
    Const,
    Expr,
    Function,
    Hole,
    If,
    Import,
    Item,
    Pass,
    Piece,
    Read,
    Register,
    Return,
    Save,
    Write,
)
from .outcomes import (
    ConflictingDemands,
    Outcome,
    Reason,
    RefusedAtBind,
    RefusedAtBuild,
    RequestRefused,
    Returned,
    UnboundLocal,
    NoSuchHole,
    NoSuchInstance,
    NoSuchUse,
    Unexpected,
    UnfilledHole,
    UnresolvedDemand,
)

# What Astichi says when it refuses, and the reason the rules have for it.
# A message that is not listed is no refusal the rules know: it is unexpected.
REFUSALS: tuple[tuple[str, type[Reason]], ...] = (
    ("slot named", RequestRefused),
    ("cannot re-bind", RequestRefused),
    ("ambiguous sequential binding", RequestRefused),
    ("no declaration accepts the binding", RequestRefused),
    ("unknown target site", NoSuchHole),
    ("unknown descendant path", NoSuchUse),
    ("unknown builder instance", NoSuchInstance),
    ("unknown source instance", NoSuchInstance),
    ("mandatory holes remain unresolved", UnfilledHole),
    ("unresolved boundary identifier demands", UnresolvedDemand),
    ("incompatible demand-port declarations", ConflictingDemands),
)
_UNBOUND = re.compile(r"local variable '(?P<name>\w+?)(__astichi_scoped_\d+)?'")


class NotOneFunction(Exception):
    """The built module does not define exactly one function to call."""


class Stopped(Exception):
    """Astichi raised while the renderer was inside one of its calls."""

    def __init__(self, stage: Stage, error: Exception) -> None:
        super().__init__(f"{stage.name}: {type(error).__name__}: {error}")
        self.stage = stage
        self.error = error


@dataclass(frozen=True)
class Stage:
    """A step of the replay, and what a refusal there is called."""

    name: str
    refused: Callable[[Reason], Outcome] | None = None

    def call[T](self, action: Callable[[], T]) -> T:
        """Run one Astichi call. Only what Astichi raises is caught here."""
        try:
            return action()
        except Exception as error:  # noqa: BLE001
            raise Stopped(self, error) from error

    def outcome(self, error: Exception) -> Outcome | Unexpected:
        text = str(error)
        if self.refused is not None and isinstance(error, (ValueError, AttributeError)):
            for words, reason in REFUSALS:
                if words in text:
                    return self.refused(reason(text))
        return Unexpected(type(error), f"{self.name}: {text}")


COMPILE = Stage("compile")
BIND = Stage("bind", RefusedAtBind)
BUILD = Stage("build", RefusedAtBuild)


def expression(expr: Expr) -> str:
    if isinstance(expr, Const):
        return repr(expr.value)
    if isinstance(expr, Read):
        return expr.symbol
    assert isinstance(expr, Pass)
    return f"astichi_pass({expr.key}{', outer_bind=True' if expr.outer else ''})"


def lines(items: tuple[Item, ...], indent: str = "") -> list[str]:
    out: list[str] = []
    for item in items:
        if isinstance(item, Import):
            out.append(f"{indent}astichi_import({item.key}{', outer_bind=True' if item.outer else ''})")
        elif isinstance(item, Write):
            out.append(f"{indent}{item.symbol} = {expression(item.value)}")
        elif isinstance(item, Return):
            value = item.value
            text = (
                "(" + ", ".join(expression(e) for e in value) + ",)"
                if isinstance(value, tuple) else expression(value)
            )
            out.append(f"{indent}return {text}")
        elif isinstance(item, Hole):
            if item.default is None:
                out.append(f"{indent}astichi_hole({item.name})")
            else:
                out.append(f"{indent}with astichi_hole({item.name}) as astichi_fallback:")
                out += lines(item.default, indent + "    ")
        elif isinstance(item, If):
            out.append(f"{indent}if {expression(item.test)}:")
            out += lines(item.then, indent + "    ")
            if item.orelse:
                out.append(f"{indent}else:")
                out += lines(item.orelse, indent + "    ")
        else:
            assert isinstance(item, Function)
            out.append(f"{indent}def {item.name}({', '.join(item.params)}):")
            out += lines(item.body, indent + "    ")
    return out or [f"{indent}pass"]


def source(piece: Piece) -> str:
    return "\n".join(lines(piece.items)) + "\n"


@dataclass
class Rendering:
    """Replays the builder actions against Astichi, each exactly as written."""

    assembly: Assembly
    compiled: dict[int, object] = field(default_factory=dict)

    def piece(self, piece: Piece) -> object:
        """One composable per piece object, so a shared piece is shared here too."""
        if id(piece) not in self.compiled:
            composable = COMPILE.call(lambda: astichi.compile(source(piece)))
            for request in piece.requests:
                composable = BIND.call(
                    lambda made=composable, asked=request: made.bind_identifier(**dict(asked))
                )
            self.compiled[id(piece)] = composable
        return self.compiled[id(piece)]

    def pieces(self) -> None:
        """Compile and bind every registered piece, in registration order."""
        for action in self.assembly.actions:
            if isinstance(action, Register):
                self.piece(action.piece)

    def builder(self) -> object:
        """The final builder, with every action applied but not yet built."""
        builder = astichi.build()
        for action in self.assembly.actions:
            if isinstance(action, Register):
                BUILD.call(
                    lambda made=builder, a=action: getattr(made.add, a.name)(self.piece(a.piece))
                )
            elif isinstance(action, Add):
                BUILD.call(lambda made=builder, a=action: self.add(made, a))
            else:
                assert isinstance(action, Save)
                saved = BUILD.call(builder.build)
                builder = astichi.build()
                BUILD.call(lambda made=builder, a=action, s=saved: getattr(made.add, a.name)(s))
        return builder

    @staticmethod
    def add(builder: object, action: Add) -> None:
        handle = builder
        for part in action.target:
            handle = getattr(handle, part)
        options: dict[str, object] = {"order": action.order}
        if action.request:
            options["arg_names"] = dict(action.request)
        getattr(getattr(handle, action.hole).add, action.source)(**options)

    def built(self) -> object:
        builder = self.builder()
        return BUILD.call(builder.build)


def call(tree: ast.Module, assembly: Assembly) -> Outcome | Unexpected:
    namespace: dict[str, object] = dict(assembly.outside)
    exec(compile(tree, "<reference>", "exec"), namespace)  # noqa: S102
    functions = [v for k, v in namespace.items() if callable(v) and not k.startswith("__")]
    if len(functions) != 1:
        return Unexpected(NotOneFunction, f"{len(functions)} functions")
    try:
        return Returned(functions[0](*assembly.arguments))
    except UnboundLocalError as error:
        # Astichi may have given the local a suffix. The symbol is what is compared.
        named = _UNBOUND.search(str(error))
        if named is None:
            raise
        return UnboundLocal(named["name"])
    except Exception as error:  # noqa: BLE001
        return Unexpected(type(error), str(error))


def run(assembly: Assembly, *, cache: object | None = None) -> Outcome | Unexpected:
    """What Astichi does with the assembly, in the model's terms.

    Only what Astichi raises inside its own calls becomes an outcome. A
    wrong engine name and any error of this module's own are raised.
    """
    requested_lower_engine()
    rendering = Rendering(assembly)
    try:
        rendering.pieces()
        if cache is None:
            composed = rendering.built()
            tree = BUILD.call(composed.to_executable_ast)
        else:
            builder = rendering.builder()
            tree = BUILD.call(lambda: builder.to_executable_ast(cache=cache))
    except Stopped as stopped:
        return stopped.stage.outcome(stopped.error)
    return call(tree, assembly)

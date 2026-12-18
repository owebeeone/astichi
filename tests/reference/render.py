"""Turn the facts into Astichi source and builder calls, and run the result.

This is the only side that imports Astichi. It must not influence what
the evaluator expects.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass, field

import astichi

from .evaluate import Outcome, RefusedAtBind, RefusedAtBuild, Returned, UnboundLocal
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


@dataclass(frozen=True)
class Unexpected:
    """Astichi did something the model has no outcome for."""

    error: str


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
    """Replays the builder actions against Astichi."""

    assembly: Assembly
    compiled: dict[int, object] = field(default_factory=dict)
    # The address of the saved root, when the only instance is a saved build.
    root: tuple[str, ...] | None = None

    def piece(self, piece: Piece) -> object:
        """One composable per piece object, so a shared piece is shared here too."""
        if id(piece) not in self.compiled:
            composable = astichi.compile(source(piece))
            for request in piece.requests:
                composable = composable.bind_identifier(**dict(request))
            self.compiled[id(piece)] = composable
        return self.compiled[id(piece)]

    def builder(self) -> object:
        """The final builder, with every action applied but not yet built."""
        builder = astichi.build()
        names: list[str] = []
        sources: set[str] = set()
        for action in self.assembly.actions:
            if isinstance(action, Register):
                getattr(builder.add, action.name)(self.piece(action.piece))
                names.append(action.name)
            elif isinstance(action, Add):
                target = action.target
                if target == self.root and len(target) > 2:
                    # A root saved more than once is addressed through its outermost name.
                    target = target[:1]
                handle = builder
                for part in target:
                    handle = getattr(handle, part)
                options: dict[str, object] = {"order": action.order}
                if action.request:
                    options["arg_names"] = dict(action.request)
                getattr(getattr(handle, action.hole).add, action.source)(**options)
                sources.add(action.source)
            else:
                assert isinstance(action, Save)
                (top,) = [name for name in names if name not in sources]
                inner = self.root if self.root is not None and top == self.root[0] else (top,)
                saved = builder.build()
                builder = astichi.build()
                getattr(builder.add, action.name)(saved)
                names, sources, self.root = [action.name], set(), (action.name, *inner)
        return builder


def call(tree: ast.Module, assembly: Assembly) -> Outcome | Unexpected:
    namespace: dict[str, object] = dict(assembly.outside)
    exec(compile(tree, "<reference>", "exec"), namespace)  # noqa: S102
    functions = [v for k, v in namespace.items() if callable(v) and not k.startswith("__")]
    if len(functions) != 1:
        return Unexpected(f"{len(functions)} functions")
    try:
        return Returned(functions[0](*assembly.arguments))
    except UnboundLocalError as error:
        return UnboundLocal(str(error))
    except Exception as error:  # noqa: BLE001
        return Unexpected(f"{type(error).__name__}: {error}")


def run(assembly: Assembly, *, cache: object | None = None) -> Outcome | Unexpected:
    """What Astichi does with the assembly, in the model's terms."""
    rendering = Rendering(assembly)
    try:
        for action in assembly.actions:
            if isinstance(action, Register):
                rendering.piece(action.piece)
    except ValueError as error:
        return RefusedAtBind(str(error))
    try:
        builder = rendering.builder()
        tree = (
            builder.build().to_executable_ast() if cache is None
            else builder.to_executable_ast(cache=cache)
        )
    except ValueError as error:
        return RefusedAtBuild(str(error))
    return call(tree, assembly)

"""Recognize a recursive graph walk independently of its owner's data schema.

The semantic inputs are an ordered adjacency list and root IDs. The diagnostic
callback is an external effect. A consumer must check its contract and the
driver that constructs these inputs before using this projection.
"""

from __future__ import annotations
import ast
from dataclasses import dataclass
from pathlib import Path

from translate import Unsupported


def require(ok: bool, detail: str) -> None:
    if not ok:
        raise Unsupported(f"graph traversal: {detail}")


def variable(node: ast.AST) -> str:
    if not isinstance(node, ast.Name):
        raise Unsupported("graph traversal requires a local name")
    return node.id


def member(test: ast.expr, vertex: str, active: str, done: str) -> str:
    match test:
        case ast.Compare(
            left=ast.Name(id=v), ops=[ast.In()], comparators=[ast.Name(id=collection)]
        ) if v == vertex and collection in (active, done):
            return "active" if collection == active else "done"
    raise Unsupported("graph traversal membership test")


@dataclass(frozen=True)
class Walk:
    function: ast.FunctionDef
    skip_set: str
    cycle_set: str
    target: str
    finish: str
    callback: tuple[ast.stmt, ...]
    adjacency: ast.expr

    @classmethod
    def find(cls, body: tuple[ast.stmt, ...]) -> Walk | None:
        candidates = []
        for node in body:
            if not isinstance(node, ast.For) or node.orelse:
                continue
            for i, fn in enumerate(node.body):
                if (
                    isinstance(fn, ast.FunctionDef)
                    and i >= 4
                    and isinstance(fn.body[0], ast.Nonlocal)
                    and any(
                        isinstance(n, ast.Call)
                        and isinstance(n.func, ast.Name)
                        and n.func.id == fn.name
                        for n in ast.walk(fn)
                    )
                ):
                    candidates.append((fn, node.body[i - 4 : i]))
        if not candidates:
            return None
        require(len(candidates) == 1, "ambiguous recursive functions")
        fn, decls = candidates[0]
        roles = []
        for stmt, init in zip(decls, ("set()", "set()", "[]", "False"), strict=True):
            if (
                not isinstance(stmt, ast.Assign)
                or len(stmt.targets) != 1
                or ast.unparse(stmt.value) != init
            ):
                raise Unsupported("graph traversal state initialization")
            roles.append(variable(stmt.targets[0]))
        active, done, order, failed = roles
        args = fn.args.args
        require(
            len(args) == 2
            and not fn.decorator_list
            and not fn.returns
            and not fn.type_params,
            "visitor signature",
        )
        vertex, path = (a.arg for a in args)
        require(
            ast.unparse(fn.args) == f"{vertex}, {path}" and len(fn.body) == 8,
            "visitor body",
        )
        flag, skip, cycle, push, loop, pop, mark, finish = fn.body
        require(ast.unparse(flag) == f"nonlocal {failed}", "failure flag")
        if (
            not isinstance(skip, ast.If)
            or skip.orelse
            or not isinstance(cycle, ast.If)
            or cycle.orelse
        ):
            raise Unsupported("graph traversal conditionals")
        match skip.test:
            case ast.BoolOp(op=ast.Or(), values=[ast.Name(id=stop), test]) if (
                stop == failed
            ):
                skip_set = member(test, vertex, active, done)
            case _:
                raise Unsupported("graph traversal early stop")
        require([ast.unparse(n) for n in skip.body] == ["return"], "skip")
        cycle_set = member(cycle.test, vertex, active, done)
        require(
            [ast.unparse(n) for n in cycle.body[-2:]] == [f"{failed} = True", "return"],
            "back edge",
        )
        require(
            ast.unparse(push) == f"{active}.add({vertex})"
            and ast.unparse(pop) == f"{active}.remove({vertex})"
            and ast.unparse(mark) == f"{done}.add({vertex})",
            "stack or completion update",
        )
        if not isinstance(loop, ast.For) or loop.orelse:
            raise Unsupported("graph traversal successor loop")
        successor = variable(loop.target)
        require(
            len(set([*roles, fn.name, vertex, path, successor])) == 8,
            "aliased graph roles",
        )
        match loop.body:
            case [
                ast.Expr(
                    value=ast.Call(
                        func=ast.Name(id=rec),
                        keywords=[],
                        args=[ast.Name(id=child), trail],
                    )
                )
            ] if (
                rec == fn.name
            ):
                require(
                    child in (successor, vertex)
                    and ast.unparse(trail) == f"[*{path}, {successor}]",
                    "recursive target",
                )
                target = "y" if child == successor else "x"
            case _:
                raise Unsupported("graph traversal recursive step")
        if ast.unparse(finish) == f"{order}.append({vertex})":
            result = "x :: next"
        elif ast.unparse(finish) == f"{order}.insert(0, {vertex})":
            result = "next ++ [x]"
        else:
            raise Unsupported("graph traversal result update")
        return cls(
            fn, skip_set, cycle_set, target, result, tuple(cycle.body[:-2]), loop.iter
        )

    def lean(self) -> str:
        scan = (Path(__file__).parent / "Walk.lean").read_text().strip()
        binder = "y" if self.target == "y" else "_"
        return scan + f"""

def visit (g : Graph) : Nat → List Nat → Nat → List Nat → Outcome
  | 0, _, _, _ => .error none
  | fuel + 1, active, x, done =>
    if x ∈ {self.skip_set} then .ok done
    else if x ∈ {self.cycle_set} then .error (some x)
    else
      match scan (fun {binder} => visit g fuel (x :: active) {self.target}) (g x) done with
      | .error err => .error err
      | .ok next => .ok ({self.finish})

def traverse (g : Graph) (nodes : List Nat) : Outcome :=
  match scan (visit g (nodes.length + 1) []) nodes [] with
  | .error err => .error err
  | .ok order => .ok order.reverse"""

"""External, opt-in proof obligation. Representation never depends on a claim."""

from dataclasses import dataclass

from open_fragments import Assembly, Unsupported
from translate import identifier, sequence


@dataclass(frozen=True)
class Guard:
    """Require a leading transaction guard, for every completion of one block."""

    key: str
    hole: str

    def prove(self, a: Assembly) -> str:
        t = a.parts[a.root].translation
        if t.keys != [self.key] or list(t.sites) != [self.hole]:
            raise Unsupported("guard strategy expects one external index and one block")
        tail = sequence(t.terms[1:])
        typ = t.sites[self.hole].type
        index = f"key_{self.key}"
        if index not in tail:
            index = "_" + index
        # The conclusion names the actual generated function. Dropping, bypassing
        # or changing the first call breaks definitional equality with substitute.
        return f"""
def remainder ({index} : Nat) (hole_{self.hole} : {typ}) : Block :=
  {tail}

theorem openGuard (i : Nat) (h : {typ}) (c : Context) (g : Nat)
    (wire : c.key i = g) : Protects (model_stage0 i h) c g :=
  substitute (remainder i h) i c g wire

theorem activeGuard (i : Nat) (h : {typ}) (c : Context) (g : Nat)
    (wire : c.key i = g) (on_ : c.active g = true) (f v : Nat) (s : State) :
    execute (model_stage0 i h) c f v s =
      enterStep (execute (remainder i h) c f v) (looked s g) :=
  enter (remainder i h) i c g wire on_ f v s
"""

    def apply(
        self, a: Assembly, reference: str, owner: int, *, closed: bool = False
    ) -> str:
        if type(owner) is not int or owner < 0:
            raise ValueError("owner must be a natural number")
        reference = identifier(reference)
        theorem = ""
        for n, item in enumerate(a.history[1:], 1):
            if "unsupported" in item:
                continue
            params = item["parameters"]
            binders = " ".join(f"({p} : {typ})" for p, typ in params.items())
            index = f"index_root_{self.key}"
            if index in params:
                binders += f" (wire : {index} = {owner})"
            args = " ".join(params)
            theorem += f"""
theorem stage{n} {binders} (active : Nat → Bool) :
    Protects (model_stage{n} {args}) ⟨id,active⟩ {owner} := by
  apply {reference}.openGuard
  {"exact wire" if index in params else "rfl"}
"""
        if closed and "unsupported" not in a.history[-1]:
            theorem += f"""
theorem completeGuard (active : Nat → Bool) :
    Protects model_complete ⟨id,active⟩ {owner} := by
  apply {reference}.openGuard
  rfl
"""
        return theorem

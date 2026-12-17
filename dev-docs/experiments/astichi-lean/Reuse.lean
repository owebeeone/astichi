import Contracts

-- The declaration supplies owner 1. Each output contributes its first index.
def protectedPrefix (i : Nat) : Prop :=
  ∀ (active : Nat → Bool), active 1 = false →
    ∀ (s : State) (tail : Step),
      rejected 0 s (guardTx ⟨id, active⟩ i tail s)

theorem protectOwner : protectedPrefix 1 := by
  intro active off s tail
  exact inactive ⟨id, active⟩ (fun _ => 1) 0 1 rfl off s tail

theorem wrongOwner : ¬ protectedPrefix 0 := by
  intro h
  exact wrongFirst (h unrelated.active rfl initial (updateStep unrelated 1 0 0))

-- Separate hand model of a value-dependent key mutation.
def selected (trigger value : Nat) := if value = trigger then 0 else 1

theorem rareFailure (trigger : Nat) :
    ¬ (∀ v, rejected 0 initial
      (setter unrelated (selected trigger v) (selected trigger v) 0 v initial)) := by
  intro h
  have absent := (h trigger).2.2
  by_cases z : trigger = 0 <;>
    simp [selected, setter, guardTx, unrelated, enterStep, initial, looked, updateStep,
          writeField, eq_comm (a := 0) (b := trigger), z] at absent

#print axioms protectOwner
#print axioms wrongOwner
#print axioms rareFailure

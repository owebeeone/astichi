import Model

theorem leftId (a : Step) : seqStep skipStep a = a := rfl

theorem rightId (a : Step) : seqStep a skipStep = a := by
  funext s
  unfold seqStep
  cases a s with | mk e t => cases e <;> rfl

theorem associativity (a b c : Step) :
    seqStep (seqStep a b) c = seqStep a (seqStep b c) := by
  funext s
  unfold seqStep
  cases a s with | mk e t => cases e <;> rfl

theorem concatRun (xs ys : List Stmt) :
    run (xs ++ ys) = seqStep (run xs) (run ys) := by
  induction xs with
  | nil => rfl
  | cons x xs ih =>
    change seqStep (denote x) (run (xs ++ ys)) = _
    rw [ih, ← associativity]
    rfl

theorem stopRun (xs ys : List Stmt) (s t : State) (e : Exit)
    (h : run xs s = (e,t)) (abrupt : e ≠ .normal) :
    run (xs ++ ys) s = (e,t) := by
  rw [concatRun]
  unfold seqStep
  rw [h]
  cases e <;> simp_all

theorem selection (s : State) :
    (selectSite (some [Stmt.fail]) none).map (fun xs => (run xs s).1) = some .runtimeError ∧
    (selectSite (some [Stmt.fail]) (some [.pass])).map (fun xs => (run xs s).1) = some .normal ∧
    selectSite (α := Nat) none none = none ∧
    selectSite (α := Nat) none (some []) = some [] ∧
    (run [.write 0 1, .write 0 2] s).2.trace = (s.trace ++ [.write 1]) ++ [.write 2] :=
  by repeat first | constructor | rfl

theorem discarded (nested : Option (List Stmt)) :
    selectSite nested (some [.pass]) = some [.pass] := rfl

theorem fallbackCounterexample :
    ¬ (∀ payload, (selectSite (some [Stmt.fail]) payload).map
      (fun xs => (run xs initial).1) = some .runtimeError) := by
  intro h
  have bad := h (some [.pass])
  contradiction

def rejected (field : Nat) (s : State) (out : Exit × State) : Prop :=
  out.1 = .runtimeError ∧ out.2.fields field = s.fields field ∧
  Event.entered ∉ out.2.trace.drop s.trace.length

theorem inactive (c : Context) (owner : Nat → Nat) (f i : Nat)
    (wired : c.key i = owner f) (off : c.active (owner f) = false)
    (s : State) (next : Step) : rejected f s (guardTx c i next s) := by
  simp [guardTx, wired, off, rejected, looked]

theorem authorized (c : Context) (owner : Nat → Nat) (f i : Nat)
    (wired : c.key i = owner f) (on_ : c.active (owner f) = true)
    (s : State) (next : Step) :
    guardTx c i next s = enterStep next (looked s (owner f)) := by
  simp [guardTx, wired, on_]

theorem substitution (c : Context) (owner : Nat → Nat) (f i : Nat)
    (wired : c.key i = owner f) (off : c.active (owner f) = false)
    (s : State) (j v : Nat) :
    rejected f s (guardTx c i skipStep s) ∧
    rejected f s (setter c i j f v s) ∧
    rejected f s (guardTx c i (seqStep skipStep (run [.write f v])) s) :=
  ⟨inactive c owner f i wired off s _, inactive c owner f i wired off s (updateStep c j f v),
   inactive c owner f i wired off s _⟩

def unrelated : Context := ⟨id, fun g => g == 0⟩

theorem controls :
    let intact := guardTx unrelated 1 (denote .fail) initial
    let bypass := enterStep (denote .fail) (looked initial 1)
    intact.1 = bypass.1 ∧ intact.2.fields 0 = bypass.2.fields 0 ∧
    rejected 0 initial intact ∧ ¬ rejected 0 initial bypass ∧
    (denote .fail initial).1 ≠ (guardTx unrelated 0 skipStep initial).1 ∧
    (setter unrelated 0 1 0 0 initial).1 = .returned 0 ∧
    (setter unrelated 0 0 0 2 initial).2.fields 0 = ⟨0, some 2⟩ := by
  simp [rejected, guardTx, enterStep, unrelated, initial, looked, denote, setter,
    updateStep, writeField, skipStep]

#print axioms inactive
#print axioms authorized
#print axioms controls
#print axioms leftId
#print axioms rightId
#print axioms associativity
#print axioms concatRun
#print axioms stopRun
#print axioms selection
#print axioms discarded
#print axioms fallbackCounterexample
#print axioms substitution

theorem wrongFirst : ¬ rejected 0 initial (setter unrelated 0 1 0 0 initial) := by
  intro h
  have bad := h.1
  contradiction

theorem wrongBoth : ¬ rejected 0 initial (setter unrelated 0 0 0 2 initial) := by
  intro h
  have bad := h.2.1
  contradiction

#print axioms wrongFirst
#print axioms wrongBoth

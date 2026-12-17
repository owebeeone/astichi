import Contracts

namespace Open

-- Structural layer. Retain syntax and sites even when execution is unsupported.
inductive Shape where
  | block | scalar | positional | named | parameter | elifClause | identifier

structure Port where
  name : String
  shape : Shape
  path : List String

structure Source where
  name : String
  text : String
  locatedSyntax : String
  demands : List Port
  limitations : List String

inductive Tree where
  | fragment (source : Source)
  | bind (base : Tree) (name value : String)
  | insert (base : Tree) (path : List String) (order occurrence : Int) (child : Tree)

-- Conservative relation for syntax without an interpreter. Never evidence of safety.
def unknown (_ : Tree) (_ : State) (_ : Exit × State) : Prop := True

-- Local variables belong to one invocation, slots to shared state.
structure Frame where
  context : Context
  field : Nat
  proposed : Nat
  current : Nat
  candidate : Nat

abbrev Rest := Frame → Step
abbrev Block := Frame → Rest → Step

def finish : Rest := fun _ => skipStep
def start (c : Context) (field value : Nat) : Frame := ⟨c, field, value, 0, 0⟩
def execute (p : Block) (c : Context) (field value : Nat) : Step :=
  p (start c field value) finish

def nop : Block := fun a k => k a
def chain (p q : Block) : Block := fun a k => p a (fun b => q b k)
def choose (provided : Option Block) (fallback : Block) := provided.getD fallback
def ret : Block := fun _ _ s => (.returned 0, s)
def fail : Block := fun _ _ s => (.runtimeError, s)
def requireTx (i : Nat) : Block := fun a k => guardTx a.context i (k a)
def ensureTx (i : Nat) : Block := fun a k s =>
  let g := a.context.key i
  let t := looked s g
  if a.context.active g then k a t else (.runtimeError, t)
def readSlot : Block := fun a k s =>
  let slot := s.fields a.field
  k {a with current := slot.working.getD slot.current} s
def prepare : Block := fun a k => k {a with candidate := a.proposed}
def compareValues (yes no : Block) : Block := fun a k =>
  if a.current == a.candidate then yes a k else no a k
def store (value : Frame → Nat) : Block := fun a k s =>
  k a (writeField a.field (value a) s)

-- Contract defined independently of the generated terms.
def Protects (p : Block) (c : Context) (owner : Nat) : Prop :=
  ∀ (f v : Nat) (s : State), c.active owner = false →
    rejected f s (execute p c f v s)

theorem substitute (p : Block) (i : Nat) (c : Context) (owner : Nat)
    (wire : c.key i = owner) :
    Protects (chain (requireTx i) p) c owner :=
  fun f v s off => inactive c (fun _ => owner) f i wire off s (execute p c f v)

theorem enter (p : Block) (i : Nat) (c : Context) (owner : Nat)
    (wire : c.key i = owner) (on_ : c.active owner = true) (f v : Nat) (s : State) :
    execute (chain (requireTx i) p) c f v s =
      enterStep (execute p c f v) (looked s owner) :=
  authorized c (fun _ => owner) f i wire on_ s (execute p c f v)

theorem leftIdentity (p : Block) : chain nop p = p := rfl
theorem rightIdentity (p : Block) : chain p nop = p := rfl
theorem associate (x y z : Block) : chain (chain x y) z = chain x (chain y z) := rfl
theorem stopReturn (before after : Block) : chain before (chain ret after) = chain before ret := rfl
theorem stopError (before after : Block) : chain before (chain fail after) = chain before fail := rfl
theorem discard (p d : Block) : choose (some p) d = p := rfl

-- A required signature site cannot be closed by absence.
def signature : List (List String) → Option (List String)
  | [] => none
  | first :: rest => some (first ++ rest.flatten)

theorem signaturePresence : signature [] ≠ signature [[]] := by decide

#print axioms substitute
#print axioms enter
#print axioms leftIdentity
#print axioms rightIdentity
#print axioms associate
#print axioms stopReturn
#print axioms stopError
#print axioms discard
#print axioms signaturePresence
end Open

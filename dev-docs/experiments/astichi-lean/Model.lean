import Std

structure Store where
  current : Nat
  working : Option Nat
  deriving DecidableEq, Repr

inductive Event where
  | lookup (group : Nat)
  | entered
  | write (value : Nat)
  deriving DecidableEq, Repr

structure State where
  fields : Nat → Store
  cached : Nat → Bool
  trace : List Event

inductive Exit where
  | normal
  | returned (value : Nat)
  | runtimeError
  deriving DecidableEq, Repr

abbrev Step := State → Exit × State
def skipStep : Step := fun s => (.normal, s)
def seqStep (a b : Step) : Step := fun s =>
  match a s with
  | (.normal, t) => b t
  | other => other

inductive Stmt where
  | pass
  | ret (value : Nat)
  | fail
  | write (field value : Nat)

def writeField (f v : Nat) (s : State) : State :=
  { s with fields := fun i => if i = f then { s.fields f with working := some v } else s.fields i,
           trace := s.trace ++ [.write v] }

def denote : Stmt → Step
  | .pass => skipStep
  | .ret v => fun s => (.returned v, s)
  | .fail => fun s => (.runtimeError, s)
  | .write f v => fun s => (.normal, writeField f v s)

def run (xs : List Stmt) : Step := xs.foldr (fun x => seqStep (denote x)) skipStep

-- none = absent contribution, some [] = supplied empty payload.
def selectSite {α : Type} (fallback supplied : Option (List α)) :=
  supplied.orElse (fun _ => fallback)

structure Context where
  key : Nat → Nat
  active : Nat → Bool

def looked (s : State) (g : Nat) : State :=
  { s with cached := fun i => i == g || s.cached i, trace := s.trace ++ [.lookup g] }

def enterStep (next : Step) (s : State) :=
  next { s with trace := s.trace ++ [.entered] }

def guardTx (c : Context) (index : Nat) (next : Step) : Step := fun s =>
  let g := c.key index
  let t := looked s g
  if c.active g then enterStep next t else (.runtimeError, t)

def updateStep (c : Context) (second f v : Nat) : Step := fun s =>
  let slot := s.fields f
  if slot.working.getD slot.current == v then (.returned 0, s)
  else
    let g := c.key second
    let t := looked s g
    if c.active g then (.normal, writeField f v t) else (.runtimeError, t)

def setter (c : Context) (first second f v : Nat) :=
  guardTx c first (updateStep c second f v)

def initial : State := ⟨fun _ => ⟨0, none⟩, fun _ => false, []⟩

-- A bare return and fall-through both return None to a Python caller.
def observe (f : Nat) (out : Exit × State) :=
  (out.1 == .runtimeError, out.2.fields f, out.2.trace)

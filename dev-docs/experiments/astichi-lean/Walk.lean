-- A row's successors are its providers, in the order the traversal sees them.
abbrev Graph := Nat → List Nat
abbrev Outcome := Except (Option Nat) (List Nat)

def scan (step : Nat → List Nat → Outcome) : List Nat → List Nat → Outcome
  | [], done => .ok done
  | x :: xs, done =>
    match step x done with
    | .error err => .error err
    | .ok next => scan step xs next

-- On the first diagnostic the eventual partial order is unobservable.
-- The list of finished vertices is kept in reverse for constant time insertion.

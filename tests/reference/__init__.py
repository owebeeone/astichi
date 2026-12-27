"""An independent statement of what an Astichi composition means.

The model and the evaluator never import Astichi. They compute the
expected outcome of an assembly from the author's wiring alone, under
the rules in Astichi Lean `dev-docs/ReferenceRules.md`. Rule
identifiers in comments (S4, Q5, F1, X4) refer to that document. What
Astichi does differently is in Astichi Lean
`dev-docs/ReferenceFindings.md`, by finding number.

Running it, from the Astichi root:

- `uv run --with pytest pytest tests/reference -q` runs everything on
  both engines in about half a minute.
- `ASTICHI_REFERENCE_FULL=1` compares every chain of Family A with
  Astichi, in about a minute and a half. It is off by default, and
  every seventh chain (182 of 1,269) is then compared. Only the value
  `1` turns it on.
- `python -m tests.reference.survey` prints the full report with the
  smallest assembly for each difference. It runs on the engine that
  `ASTICHI_LOWER_ENGINE` selects (`auto` when unset). Its first line
  gives what was asked for and the engine that ran.

Reading a failure: the message gives what the rules expect, what
Astichi did, and the assembly as source and builder actions. A family
test names the failing assemblies only. Run the survey to see them.

`test_mutations.py` changes one decision of the evaluator at a time
and requires a recorded case to notice. When a line it mutates is
edited, update the mutant beside it.

Adding a case:

1. Add the row to Astichi Lean `dev-docs/ReferenceWitnesses.md` and
   derive the expected outcome from the rule sheet by hand.
2. Add `case(name, expected, assembly({...}, add(...), args=...))` in
   `cases.py`. `fn` wraps items in the one function, `default` makes a
   hole with a default suite, and `add("A.B", "hole", "Source",
   key="target")` is one edge.
3. If Astichi gives another answer, add `astichi=` with what it gives
   and `finding=` with the number of a new entry in the findings.
4. Astichi Lean `examples/reference.py` picks the case up. Update the
   counts it prints in `VALIDATION.md`.

Clearing a recorded difference, once Astichi is fixed:

- A case fails with "Astichi now agrees with the rules". Remove its
  `astichi=` and `finding=`.
- A writer assembly fails with "a recorded difference no longer
  occurs". Remove its row from `recorded.py`. The last test in
  `test_families.py` holds the counts that findings 1 and 2 state, so
  change those numbers there and in the findings together.
- An observed case fails with "DID NOT RAISE". Remove `unobserved=True`.

Then update the finding and the counts in the findings, the witness
table and `VALIDATION.md`.
"""

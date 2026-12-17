# What does Lean add when the comparison changes?

**17 December 2026.** The useful abstraction here is the first transaction
check and its scope. For this property a Python structural check made the
largest practical difference. Lean supplied a reusable universal statement
about the admitted model. We observed no additional Python defect uniquely
detected by Lean.

## Experiment

Run the [original experiment](README.md) and then run
`../../../.venv/bin/python -B run_reuse.py` in the same directory.
The runner writes local `reuse-results.json` and `ReuseEvidence.lean`.
It checks declared expected outcomes, audits axioms and replays both new
modules. The original model and contracts are unchanged.

[Astichi assembly](reuse.py) filled the actual ManagedDefaultProperty
comparison hole six ways alongside its original fallback. [Python comparison](compare.py)
also changed both lookup keys in two in-memory controls. Each setter body
replaced the original body in a fresh Lifecycle golden class. The two
Astichi engines produced identical admitted fixtures and observations.
Five executions per setter per engine gave 90 runs, 45 distinct inputs
including the choice of setter. These are deliberate experiments.

| Setter | Original exact shape | Prefix and owner | Three inactive samples | Active write of 2 | Inactive write of 37 blocked |
|---|---|---|---|---|---|
| Original comparison | Yes | Yes | Pass | Yes | Yes |
| Pass | No | Yes | Pass | Yes | Yes |
| Immediate return | No | Yes | Pass | No | Yes |
| Conditional return on false | No | Yes | Pass | Yes | Yes |
| Nested conditional pass | No | Yes | Pass | Yes | Yes |
| Immediate error | No | Yes | Pass | No | Yes |
| Yield | No | Unsupported | Fail | No | No |
| Both keys changed | Yes | Wrong owner | Fail | No | No |
| Keys changed only for 37 | No | Unsupported | Pass | Yes | No |

Inactive samples require the error, unchanged slots and no entry with
no active group and value 2, or the unrelated group active and value 0
or 2. The extra case uses that unrelated group. Yield silently skips
the setter body on assignment. Its failure means the required error was
absent. The conditional key control actually wrote 37. The original exact
shape allows literal indices, so it needs a separate owner check.

## What was reused

* The original exact matcher accepted zero of six changed contributions.
  A new restricted prefix recogniser admitted five. It checks the setter
  declaration, initial state lookup and first call, then conservatively
  screens the whole tail for scope and control-flow changes. Unknowns are
  refused. The same five passed the inactive samples.
* [Lean](Reuse.lean) applied the original inactive theorem to arbitrary
  continuations. Each engine supplied six positive key instances including
  the original and one negative instance. These 14 checks specialise the
  same two claims. They do not constitute 14 independent proofs of Python
  semantics. No change to the existing guard proof was required.
* A new hand-written conditional model and theorem establish a counterexample
  for every natural trigger, including zero where equality can return early.
  The structural checker alone already withheld approval. Automating the
  translation of that conditional remains unsupported.
* Added 31 lines of Lean and 240 lines of Python including fixture assembly,
  runner and checks. This small, deliberately chosen sample measures reuse
  after designing the new recogniser. It supplies no human-time savings
  estimate, independent holdout or proof of Python correspondence.

## Decision

Keep the narrow guard rule. Treat successful authorised updates as a separate
contract. Two admitted changes demonstrate why that matters. For a single
fixed setter the existing Python checks plus behavioural tests are easier
to justify. Before investing in a larger backend, test a family of YIDL
production choices where ownership depends on declaration data. Freeze the
recogniser first and count edits, refusals and defects caught by each method
on previously unseen choices. That would test whether proof reuse pays for
the trusted translation work.

# Composition observer pilot

See the [interface requirements](../../proposals/AstichiCompositionObserverRequirements.md).
This historical producer uses private Astichi APIs. The package now has a
[public observation context](../../../docs/reference/materialize-and-emit.md#observe-composition).
The counterexample below describes the tree before the fix.

- [observe.py](observe.py) captures surviving ordered block insertions
  before hygiene, then publishes the chosen names by occurrence after
  successful materialization. The model sees a separate final tree for
  the first time during the equality check.
- [pair.py](pair.py) samples two direct pass operands immediately after
  binding. Their position in this restricted shape identifies each
  occurrence. This is insufficient for a general observer.

On the paused development trees, a simultaneous swap of two value-form
passes became an identity during direct materialization. Recompilation
of the bound source preserved the swap. The late record matched the
wrong program. Lean checked a counterexample using the early record.
The next design should preserve that binding decision through every
later stage and fail verification if it is applied twice.

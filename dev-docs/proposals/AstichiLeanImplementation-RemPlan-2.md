# Astichi Lean implementation review · Remediation 2

Both [Code](AstichiLeanImplementation-ReviewCode-2.md) and
[State](AstichiLeanImplementation-ReviewState-2.md) closed all findings
except Code P0-1 / State P2-2 at `5195d6d144ad20934522ae7e2ca7fb9ca63915f4`.
The same exception-capture defect survives alternative spellings. Neither
reviewer classified this as a new architectural cause.

**Disposition.** Accept both reports. Within the isolated translator and
observer, require plain identifiers after Python normalisation. Refuse
uninterpreted marker-bearing names and exception capture before emitting
an executable stage. Keep the structural record. No changes to dependencies.

**Closure test.** Regress the literal keep suffix, bound keep suffix,
fullwidth E and fullwidth R, both operation orders, both engines and
ordinary controls. Check execution of the actual emitted source and
withhold the intermediate and flat claims. Replay the prior gates.

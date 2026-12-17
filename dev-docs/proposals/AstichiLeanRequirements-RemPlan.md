# Astichi Lean requirements remediation

Round 1 · 17 December 2026 · Draft snapshot `f1dc56af6000e465912ef7011cf96c3331b80534`

Both independent reports identified one ambiguity. Treat it as blocking
because the wrong branch could satisfy a property the executed code violates.
One clarification of the existing Astichi rule addresses both findings.

| Finding | Disposition | Closure check |
|---|---|---|
| Safety P2-1 | Specify the local insert condition, including supplied no-ops. | With a raising fallback, no insertion must raise and an inserted `pass` must complete normally. |
| Consistency P3-1 | Specify that replacement discards the fallback and its nested demands. | Retrace the unfilled, replaced, ordered and discarded-demand examples in `tests/test_build_merge.py` and `tests/test_lower_engine_materialization_subset.py`. |

The owner ran an in-memory Astichi probe against the existing implementation.
The unfilled site raised `RuntimeError`, a supplied `pass` returned normally
and an inserted `return 2` returned 2. The reviewers will independently
compare the revised requirement with their original examples.

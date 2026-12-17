# Astichi Lean requirements review

**GO for planning** · 17 December 2026

Both reviewers accepted the [requirements](AstichiLeanRequirements.md) at
isolated snapshot `52986cc7c9ecd05a822564842be2d7723af9957d`. This verdict
covers requirements readiness only. Python correspondence, interface design
and implementation remain open.

| Round | Consistency and feasibility | Mathematical safety |
|---|---|---|
| Initial | [GO with P3-1](AstichiLeanRequirements-ReviewConsistency.md) | [NO-GO on P2-1](AstichiLeanRequirements-ReviewSafety.md) |
| After one [remediation](AstichiLeanRequirements-RemPlan.md) | [GO, closed](AstichiLeanRequirements-ReviewConsistency-2.md) | [GO, closed](AstichiLeanRequirements-ReviewSafety-2.md) |

Both reviewers independently identified the same missing selection condition.
A supplied no-op replaces a raising fallback. Treating it as an absent
insertion would prove a false guarantee. The owner reproduced all three
branches in memory. Both original reviewers rechecked the corrected draft.
No open findings remain.

## Reproducing the review object

The two review commits were local to a temporary clone of Astichi at
`ed8dce8680a0f4ff84ceec6b50b5de4fd086cd83`. Compare content using
`git hash-object` on each file. The index entry was unchanged across rounds.

| File | Git blob |
|---|---|
| dev-docs/README.md | `35d71f8d32b0494c21870ef8eb70b43ba40302bc` |
| Initial requirements | `77b36db3cac7af59d8f93d30ce8623f69a954e9c` |
| Reviewed requirements | `ddc7d3f0092374e1a12f27ff2af8e3414a6c65e4` |

The only change from round one is preserved below.

```diff
@@ -48,3 +48,14 @@ An open hole stands for a possible insertion. It becomes a no-op only when
-the composition rules give it empty statement behaviour. A hole with a
-fallback takes the fallback's meaning. An unknown effect cannot safely be
-treated as a no-op, and the Python value `None` is a value in its own right.
+the composition rules give it empty statement behaviour. An unknown effect
+cannot safely be treated as a no-op. The Python value `None` is a value in
+its own right.
+
+For a defaulted block hole, select the fallback only when no local insert
+shell targets that site. Otherwise sequence the supplied insertions in
+composition order and discard the fallback, including its nested demands.
+Branch selection depends on the presence of an insertion, even if its
+execution has no effect.
+
+For example, suppose the only statement in a function is a defaulted block
+hole whose fallback raises `RuntimeError`. Leaving it unfilled must raise.
+Supplying `pass` instead must complete normally. A proof of unconditional
+rejection over both completions would therefore be false.
```

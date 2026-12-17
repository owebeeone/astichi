# Astichi Lean requirements — CONSISTENCY-AXIS REVIEW

**Review object:** `dev-docs/proposals/AstichiLeanRequirements.md` and index entry, discussion draft dated 17 December 2026, Astichi `f1dc56af6000e465912ef7011cf96c3331b80534`  
**Baseline:** Astichi `ed8dce8680a0f4ff84ceec6b50b5de4fd086cd83`, isolated snapshot inspected directly and with `git show`  
**Date:** 17 December 2026  
**Axis:** Internal agreement, controlling contracts and architectural feasibility. Independent, adversarial, read-only. The other axis runs in parallel. Nothing here relies on it. Filed verbatim by the lane owner.

**Verdict: GO** — one P3 clarification, no blockers to planning.

---

## 0. Evidence base

`git rev-parse HEAD` and `git status --short` confirmed the same clean snapshot at start and end. `git show` confirmed parent and two-file scope. Read draft lines 1–235, index diff, workspace and repository guidance, Single-Source Summary §§1, 3.3–3.4, 5.3–5.4, Coding Rules §§6–7, `src/astichi/model/composable.py` and `descriptors.py` lines 337–410. Inspected existing tests below without execution.

## Problem, requirement provenance, and scope

The user needs reusable guarantees over open compositions, including false contracts and inactive-owner rejection. A finished setter cannot establish these universally. The draft separates model, proof and Python correspondence. Its limited experiment permits explicit unsupported semantics while retaining structural representation. Only the draft and index are authorized. All implementations and dependencies remain reference-only. No infrastructure prerequisite or interface freeze follows.

## 1. Findings

### [P3-1] Fallback selection lacks an explicit condition

Draft lines 47–50 say a hole with a fallback takes its meaning. A filled defaulted hole still has a fallback before materialisation. In `tests/test_build_merge.py` lines 36–56, the fallback returns 1 and the insertion returns 2. Applying the sentence literally predicts 1. Summary §1 requires the materialiser to discard the fallback when filled. Clarify that only an unfilled site selects it. Check the wording against that example, the discarded nested demand at lines 79–95 and the unfilled case in `tests/test_lower_engine_materialization_subset.py` lines 105–125.

## 2. Invariant analysis

Descriptors expose addresses, default presence and binding demands. They promise no complete execution model. Lines 163–179 correctly require investigating the gap. Ordered insertions, hygiene, generator-changing suffixes, independent owner identity, nonvacuity and four evidence outcomes remain compatible. No supersession is claimed.

## 3. Risks and next action

Carry the fallback clarification into planning and distinguish template proof coverage from generator-wide selection coverage.

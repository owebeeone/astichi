# Astichi Lean requirements — SAFETY-AXIS REVIEW

**Review object:** `dev-docs/proposals/AstichiLeanRequirements.md` and index entry, discussion draft at `f1dc56af6000e465912ef7011cf96c3331b80534`, 17 December 2026  
**Baseline:** Astichi `ed8dce8680a0f4ff84ceec6b50b5de4fd086cd83`, inspected through `git show` and clean snapshot files  
**Date:** 17 December 2026  
**Axis:** Mathematical soundness and safety of composition. Independent, adversarial, read-only. The other axis runs in parallel. Nothing here relies on it. Filed verbatim by the lane owner.

**Verdict: NO-GO** — One P2 blocks. I pre-commit to GO on a revision that resolves P2-1 as specified.

---

## 0. Evidence base

`git rev-parse HEAD`, `git show -s` and `git status --short` confirmed the stated snapshot, parent and clean tree at both boundaries. `git show --stat` confirmed only two changed files. Read draft lines 1–235, README index diff, workspace and repository instructions, `AstichiSingleSourceSummary.md` lines 154–171, 232–280, 784–790, 1142–1160 and `AstichiCodingRules.md` lines 217–254. No builds or edits.

## Problem, requirement provenance, and scope

The user requires faithful representation even for incorrect fragments and guarantees over every valid completion. An unconditional fallback rule can describe a different program. A local requirements clarification suffices. Only the draft and index are authorized. Implementation and dependencies remain reference-only. No infrastructure prerequisite or interface decision is justified.

## 1. Findings

### [P2-1] Fallback meaning lacks its selection condition

Draft lines 47–50 assign fallback meaning to a hole with a fallback. Lines 64–65 and 82–87 leave selection implicit. Astichi’s materializer discards a fallback when a local insert shell targets the site (`AstichiSingleSourceSummary.md` lines 154–163).

Consider a fallback that raises `RuntimeError` and a supplied insertion that returns normally. Applying line 49 literally models rejection even though execution returns. The representation must preserve selection independently of the desired contract.

Require the model to use the fallback only when no local insert shell targets the site. Otherwise sequence the selected inserts and discard the fallback, even when the selected contribution does nothing. Close with paired examples showing the unfilled case raises and a supplied no-op completes normally.

## 2. Invariant analysis

Lines 70–92 and 152–159 address nested holes, empty domains, binding changes and generator conversion. Independent owner selection and wrong-key mutations expose circular guard specifications. Lines 185–202 prevent a model-only theorem from passing as executable proof.

## 3. Risks and next action

Clarify fallback selection before planning. Python correspondence remains explicitly open.

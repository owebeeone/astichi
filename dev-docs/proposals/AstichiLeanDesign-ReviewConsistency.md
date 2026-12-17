# Astichi Lean design and implementation plan — CONSISTENCY-AXIS REVIEW

**Review object:** Astichi `6bed004047bf2f58ee38e40358a360e9299179d6`, proposed design and plan, 17 December 2026  
**Baseline:** Astichi `137e8329ae349636fe5b81b228b7f63cb333e6d1`, requirements read via `git show`  
**Date:** 2026-12-17  
**Axis:** Internal consistency, controlling contracts and architectural feasibility. Independent, adversarial, read-only. The other axis runs in parallel. Nothing here relies on it. Filed verbatim by the lane owner.

**Verdict: GO** — Two local P3 findings. No architectural blockers.

---

## 0. Evidence base

`git rev-parse HEAD`, `git show -s` and `git status --short` confirmed the same revision, parent and clean tree at both boundaries. Read `dev-docs/proposals/AstichiLean{Requirements,Design,ImplementationPlan,Findings}.md` in full and `dev-docs/README.md` lines 22–27. Compared the single-source summary §§3.3–3.4 and 8, public composable, descriptor and assembly references, corresponding model interfaces, marker shapes, native matrix gate and tests for descriptors, ordered merges, assembly and parameters. No builds or probe reruns.

## Problem, requirement provenance, and scope

Requirements lines 15–38 and 215–227 identify the gap between a model proof and generated Python. The user authorised design and planning documents before implementation. The four changed documents respect that boundary. All implementations and dependencies remain reference-only. Public observation plus capture of authored inputs offers a plausible route without infrastructure changes. The separate metadata finding correctly limits its conclusion to an observed configuration.

## 1. Findings

### [P3-1] No-entry negative control lacks a faulty execution path

Implementation plan lines 79–84 require an entering, raising continuation to fail no-entry. Plugging it into the correct inactive guard never calls it. An active owner falls outside that claim. Specify a bypassed guard on an inactive owner. Check that the resulting trace records entry while the exception and both slots match expected rejection. This isolates the distinction required by design lines 160–164.

### [P3-2] Report instructions give conflicting outcome counts

Implementation plan lines 123–125 request four outcomes per obligation. Requirements lines 198–207 require one. A reporter following the plan literally could assign contradictory statuses to one theorem. Specify one of four outcomes per scoped obligation and check that a proven model and unsupported Python correspondence produce separate records.

## 2. Invariant analysis

Descriptor tests lines 117–127 support staged descendant addresses. Merge tests lines 178–184 and 451–469 support tie ordering. Selection precedes identity reduction, and unresolved inputs remain distinct from empty contributions. Whole-function checks address capture and generator conversion. Universal YIDL coverage remains explicitly separate from template proof.

## 3. Risks and next action

Clarify the two local checks before executing the experiment. Actual Python correspondence remains an experimental question.

# Astichi Lean design and implementation plan — SAFETY-AXIS REVIEW

**Review object:** Astichi `6bed004047bf2f58ee38e40358a360e9299179d6`, committed proposals under `dev-docs/proposals/`, 17 December 2026  
**Baseline:** Astichi `137e8329ae349636fe5b81b228b7f63cb333e6d1`, read with `git show`  
**Date:** 17 December 2026  
**Axis:** Mathematical soundness, failure paths and scope. Independent, adversarial, read-only. The other axis runs in parallel. Nothing here relies on it. Filed verbatim by the lane owner.

**Verdict: GO** — zero blocking or advisory findings for experiment planning.

---

## 0. Evidence base

`git rev-parse HEAD` and `git status --short` showed the same revision and clean tree at both boundaries. `git show` confirmed the parent, four-file change and index entry. Read `AstichiLeanRequirements.md` lines 1–246 at baseline, `AstichiLeanDesign.md` lines 1–244, `AstichiLeanImplementationPlan.md` lines 1–153 and `AstichiLeanFindings.md` lines 1–50 at HEAD. Consulted workspace and member instructions, project summary §§2.1 and 5.4 and coding rules §§1–2. No builds or independent probe reruns.

## Problem, requirement provenance, and scope

The user requested review before implementation. Requirements lines 215–246 identify the gap between a checked model and real generated Python. Lines 35–38 and 229–233 permit an initial restricted family. The design preserves broader representation and universal selection obligations. Only proposal documents and their index changed. Existing public observation plus source capture offers a supported route around unreliable fallback metadata. F1 separates native parity investigation from this experiment. No dependency changes, interface freeze or unsupported prerequisites.

## 2. Invariant analysis

- A supplied `pass` suppresses a raising fallback before identity reduction. Unknown effects, unresolved parameters and cyclic expansion cannot supply empty successful witnesses. Design §§2–4 and plan §§1–2 preserve these distinctions.
- A suffix can shadow a name, introduce `yield` or swallow rejection. Design §5 requires enclosing-context checks before substitution. Plan §4 challenges all three.
- A wrong key cannot redefine the owner. An always-rejecting guard fails active entry. Entering then raising fails the trace claim despite identical field observations. Plan §§3–4 distinguish these from second-key wiring failure.
- Design §§5–6 and plan §5 require witnesses, coverage and correspondence. Example agreement cannot establish universal execution. Unsupported reachable cases block proof, while an in-domain checked counterexample can refute it.

## 3. Risks and next action

Translation, helper contracts and shared-slot fidelity remain explicitly trusted or open. Seek separate implementation authorization before starting the proposed observer experiment.

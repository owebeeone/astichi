# Astichi Lean implementation — State-AXIS REVIEW

**Review object:** Astichi `16aca473b58e5262dbcf15278bac1a5f4d524d47..992147b237bf512884ed47115aa07e1e610a9a9e`, `dev-docs/experiments/astichi-lean` and index, aggregate implementation gate. Requirements discussion draft at `137e8329ae349636fe5b81b228b7f63cb333e6d1`, 17 December 2026.
**Baseline:** Astichi `992147b237bf512884ed47115aa07e1e610a9a9e`, reference-only yidl-lifecycle `e247dc9561c9480d6ef1d28079fd394f1659f515`. Clean working trees and matching HEADs before and after inspection. Read checked-out sources and `git show` for the draft.
**Date:** 17 December 2026
**Axis:** State transitions, recovery and evidence integrity. Independent, adversarial, read-only. The other axis runs in parallel. Nothing here relies on it. Filed verbatim by the lane owner.

**Verdict: NO-GO** — Three P2 findings block. I pre-commit to GO on a revision that resolves P2-1 through P2-3 as specified.

---

## 0. Evidence base

Read workspace and member instructions, summary §§1–2, 5, 8, coding rules, requirements, design §§1–6, plan §§1–5, experiment docs, Lean modules, observer, translator, cases and runners. `test_open.py` passed 13 tests. In-memory probes reproduced both translation failures under Python and native engines. No builds.

## Problem, requirement provenance, and scope

The user required generating Lean from open composables and composing it through insertions. Finished-output proofs alone missed this behavior. The diff stays within the authorized experiment and index. Public Astichi operations reproduced the failures. Local observer and runner corrections suffice. Production Astichi, YIDL, Lifecycle and infrastructure remain reference-only.

## 1. Findings

### [P2-1] Discarded fallback retains a required key

`translate.py:152–184` and `open_fragments.py:283–301` track ancestry for sites but collect keys globally. In `def f(state)`, put `state._y_require_active_transaction(astichi_bind_external(group))` inside defaulted `body`. Insert `pass`. Astichi closes to `pass`, yet `application(closing=True)` raises `Root.group: unbound`. Requirements 52–56 discard nested demands. Track key uses by selected branch. Test this case and retain the obligation when another live site uses `group`.

### [P2-2] Exception recognition ignores a captured binding

`translate.py:130–135,205–212` accepts `def RuntimeError(state): astichi_hole(body)` filled with `raise RuntimeError()`. Both translations produce `fail` and `closed_model` emits equality, yet calling the materialized function raises `TypeError`. Binding the function identifier to `RuntimeError` reproduced this too. Requirements 182–186 require preserving resolution or withholding admission. Reject these captures and regression-test both spellings alongside an ordinary function.

### [P2-3] Evidence hashes can describe unchecked inputs

`run_open.py:103–140,199–204,250–277` hashes inputs only after replay. Edit `Open.lean` after the second replay before hashing. The report attributes earlier proofs to the new bytes, violating design §6. Capture input identities before verification and reject drift before publication. Test a mutation between replay and reporting.

## 2. Invariant analysis

Cycle rejection preserved history. Selected nested holes remained mandatory. Unsupported insertions withheld execution claims. `Open.lean:69–85` preserves inactive rejection and abrupt termination.

## 3. Risks and next action

Concurrent writers share generated filenames. Keep runs serial. Correct the three findings and rerun both engines with Lean replay.

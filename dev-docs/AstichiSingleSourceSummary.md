# Astichi Single-Source Summary

This is the active summary document for Astichi.

Use this first. It is intentionally self-contained. It should be enough for a
new AI or engineer to continue the project without reading the rest of
`dev-docs/`.

`dev-docs/AstichiSingleSourceSummary.md` and `dev-docs/AstichiCodingRules.md`
are the only active dev-docs. Everything else under `dev-docs/history/` is
archival context only: frozen, non-authoritative, and not required for active
work.

## 1. Current snapshot

- [Staged placement](../docs/reference/addressing.md#descendant-paths)
  uses the shell bodies captured by address resolution, including shells
  inside ordinary functions and branches. Each build places contributions
  on its original targets once. Newly inserted shells become addressable
  in a subsequent build. Recompiled hosts use concrete syntax for
  descendant target lookup and cache identity. Ordinary root placement
  can still use the native placeholder.
- [Composition observation](../docs/reference/materialize-and-emit.md#observe-composition)
  starts before identifier binding. A [shared plan](../src/astichi/materialize/plan.py)
  records which name and parameter occurrences a request selects, including
  identity substitutions. Both engines apply a batch simultaneously. A native
  overlay is usable only when its syntax agrees with the plan. Otherwise the
  common implementation supplies the tree.
- The immediate insertion owner supplies explicit forwarding. Retained
  shells preserve the sequence of owners across builds. The generated AST
  cache includes those owners in its key. Neither materialization nor
  emission replays a combined list of earlier requests. Observers receive
  selected occurrences linked to their predecessors and suppliers, the
  surviving statement layout, lexical decisions and a detached executable.
  See the [scope and limits](proposals/AstichiCompositionObserverRequirements.md).
  Observations now distinguish a binding origin from its physical path of
  insertion serials. Reuse prefixes the path. Optional `insert` and
  `select_fallback` callbacks expose placement and branch decisions.
  [Branch selection](../src/astichi/materialize/branches.py) retains each
  conditional forwarding input until same-suite replacements are known.
  Losing the last declaration for that request on that owner retracts
  dependent steps and resumes outer lookup. Cache identity includes this
  history. Both native and Python operation streams mark selected defaults.
  See [forwarding regressions](../tests/test_fallback_forwarding.py) and
  [observer tests](../tests/test_observation.py). Independent review is pending.
- A build issues every registered piece its own copy of the requests it
  holds, including those on retained shells. One bound object used at two
  nested positions is therefore two owners. Replacing the inner default
  resumes at the outer use, and two uses of a swap apply twice. A saved
  assembly, a later fill and either cache warm-up order give the same
  result as separately bound pieces. Each observed attempt records the
  use whose request the build applied. One instance placed at several
  sibling sites still shares one copy. The open review findings on
  insertion paths and the native plan are unchanged.
- Import declarations are collected through ordinary conditionals, loops
  and definitions, so binding one always selects it. A default suite is
  its own owner. A declaration anywhere inside it, including in a nested
  function or class, renames uses in that suite only and supplies an
  inserted reader only while the default is selected. Replacing the
  default leaves the enclosing function's reads and parameters as
  authored. See the [placement regressions](../tests/test_fallback_forwarding.py).
- Observation places every physical use on its own path. One edge that
  fills the same target in two places records two insertions. A sole root
  saved again keeps its path on the new wrapper, so a later fill lands
  under the default it replaces. Insert shells that arrive in recompiled
  source are placed when the piece is registered. A piece's evidence is
  indexed again after its own splices, before an edge overlay copies it.
  Only declarations are reported as supply sites. An edge overlay that
  redirects a child's already bound read is refused under observation.
  The ordinary build of that assembly is unchanged.
- Both lower plans discard a default nested in a replaced default. The
  native package marks a defaulted block hole with the `has_default`
  record flag, so `describe()` and the lower plan agree with the native
  plan when compilation is deferred. The Python package writes the same
  flag. [Native tests](../tests/test_native_engine_occurrence_store.py)
  cover this in a clean process without the test matrix.
- A bound read in one inserted piece is safe from a private write in
  another. When no scope around the read binds the name, the spelling
  denotes something outside the tree. Every binding of it elsewhere is
  then renamed, whichever comes first. Names that `builder.assign`
  publishes are exempt, and so is a name the function itself binds.
  See the [hygiene regressions](../tests/test_hygiene_bound_reads.py).
- The owner a piece is inserted into supplies an
  `astichi_import(name, outer_bind=True)` inside the piece's function, as
  it already did for an outer pass. Open limitation: the import is left
  alone when that function binds the supplied spelling itself, because
  the rewritten source could not tell the two variables apart.
- Binding a name is refused as ambiguous when one scope holds both a
  completed marker (`bound=True`) and an open marker of that name. This
  covers recompiled source, where the history of the first bind is gone.
  An owner around the scope can still redirect what it holds.
- [`tests/reference`](../tests/reference) is an independent reference
  for composition. A small model states pieces, requests and builder
  actions with no Astichi import. Its evaluator computes the expected
  outcome and the ordered owners of every boundary read, and declines
  to answer what its rules do not cover. The tests render each
  assembly, run it on both engines and compare outcomes, including the
  reason of a refusal, then the observed routes, default selections
  and supply sites by the names of the uses involved. Generated
  families cover chains of renaming owners, nested defaults and a
  writer beside a reader. Each known difference is held to exactly
  what Astichi does today and names its finding. Run
  `uv run --with pytest pytest tests/reference -q` for the suite. By
  default every seventh chain is compared with Astichi, and
  `ASTICHI_REFERENCE_FULL=1` compares all of them. Run
  `python -m tests.reference.survey` for the full report. The package
  docstring says how to add a case and how to clear a difference. The
  rules and the open findings are in Astichi Lean `dev-docs`.
- `bind_identifier()` and `arg_names=` raise `ValueError` when a request
  selects no declaration, and the whole batch is refused. The one known
  case is `astichi_import(name, outer_bind=True)` inside a function,
  which already reads the enclosing name. Such a bind used to be accepted,
  rename nothing and still supply inserted readers.

- A function's explicitly bound import reserves its resolved name in that
  function's hygiene domain. An inserted private writer cannot take the
  name from the import, even when that writer is visited before the first
  read. An inserted writer that imports the same binding can update it.
  Both engine paths use this rule during materialization.

- Explicit `astichi_import` wiring includes declarations in ordinary Python
  classes in the owning Astichi scope, including classes under control flow.
  Collecting only leading statements loses the declaration and can give
  nested `outer_bind=True` readers an unbound hygienic name. The declaration
  and its references must reach hygiene with the same resolved name. A fresh
  insertion owns its own declarations. See [boundary markers](../docs/reference/scoping-hygiene.md#boundary-markers).

- Opt-in binding evidence for the Python materializer is described in
  [Materialize and emit](../docs/reference/materialize-and-emit.md).
  A binding snapshot associates surviving lexical occurrences and statement
  contributions with paths in the executable tree from the same run.
  A name supplied to an inner scope need not share the outer storage slot.
  The snapshot does not change allocation, caching or normal emission.
  Already lowered assembler artifacts lack that evidence and must refuse
  the request. Astichi has no dependency on a verification backend.

- Python 3.11 compatibility remains unimplemented. On 2026-10-14 the user
  narrowed the [plan](proposals/Python311CompatibilityPlan.md) and
  [design](proposals/Python311CompatibilityDesign.md): native constructor fixes,
  same-version provenance fixtures/checks, explicit 3.11 skips for Pyrolyze
  integrations, packaging/CI and full verification. No custom provenance reader
  or Pyrolyze product changes remain in scope. Earlier review verdicts cover
  the previous exact revisions; this documentation amendment does not authorize
  production work or change the supported-version declarations.
- The localized native composable handoff fix on main copies registered native
  trees/packages into temporary specialization engines and rebuilds metadata
  from the transformed tree without reparsing it. Original location text stays
  paired with its byte offsets; emitted text still determines template keys.
  Published composables are unchanged, and each specialized binding owns its
  saved native engine rather than accumulating templates in a global registry.
  Matching Python/native builds are required; there is no stale-binary fallback.
  Generic Python-AST rebuilding retains its source registration path. See
  `StructuralHandoffTask.md` and `StructuralHandoffResult.md` for scope,
  validation and measurements. No release.
- Windows wheels now use the stable ABI like Linux/macOS: `native_engine/build.py`
  also writes a plain `_astichi_native_engine.pyd`, and `hatch_build.py` bundles
  only that file under a `cp312-abi3-win_amd64` tag, deciding abi3 from the
  PyO3 feature in `native_engine/Cargo.toml`. One wheel therefore covers
  Windows CPython 3.12+ including 3.15, which had no binary wheel through
  1.1.3. See `WindowsAbi3Wheels.md` for evidence. Unreleased.
- Python 3.15 AST support: 3.15 added `is_lazy` to `ast.Import` and
  `ast.ImportFrom` (PEP 810). The native parser (`parser_ir.rs`) and managed
  `astichi_pyimport` statements (`asttools/imports.py` helpers) now set it to
  `0` when the runtime has the field, matching `ast.parse`. Without it,
  provenance round-trips failed on 3.15. Lazy-import syntax itself
  (`lazy import x`) is still unsupported by the native parser. Because provenance
  pickles load only on the Python minor version that wrote them (3.12 pickles
  fail on 3.15, and pre-3.15 pickles lack `is_lazy`), 3.15+ runtimes verify
  round-trips against their own pre-materialized goldens in
  `tests/data/goldens/provenance/<major.minor>/`. Their source body must match
  the canonical golden; the 3.12–3.14 goldens are unchanged. Released in 1.1.4.
- Native block-splice hygiene: `AssemblyScope.build()` materializes through the
  native engine (`assembly_state_materialize_to_python_ast`) without the
  builder. Through 1.1.4 that path spliced block payloads verbatim, so an
  inserted piece's locals could overwrite names bound in the target scope or by
  sibling pieces (the default `auto` engine, and so every YIDL-generated
  runtime, was affected). `splice_body_at_marker` in `materialize_ir.rs` now
  mirrors the Python lower path (`_apply_lower_block_operations`): colliding
  piece locals become `name__astichi_scoped_N`, with the same binding rules,
  order and counter. Known gap: when a piece's compile-time `keep_names`
  collides, Python renames the target binding instead; native cannot, so it
  still shares that spelling (`xfail` in `tests/test_assembler_scope.py`).
  Unreleased.
- Release preparation is configured through `gearu.toml`; `RELEASE.md` owns the
  release procedure and checks. Local candidate/exact-commit gates run the full
  declared Python test matrix, strict docs build, and isolated native wheel
  verification. Registry publication remains in the GitHub release workflow.
- Native dependencies use PyO3 0.29.3, SHA-2 0.11, and RustPython parser/AST
  0.4.0, with a refreshed Cargo lockfile. Native source builds require Rust 1.85
  or newer. Template keys retain the same lowercase SHA-256 encoding.
- Goal: composable assembly of Python source snippets via valid-Python
  marker syntax, additive builder wiring, build-time merge, materialize-time
  hygiene, and emit-time round-trip support.
- Public package exports today: `astichi.compile`, `astichi.build`,
  `astichi.Composable`, `astichi.ComposableDescription`,
  `astichi.ComposableHole`, and `astichi.TargetAddress`.
- Implemented V3 parameter holes:
  - `name__astichi_param_hole__` declares a function-parameter insertion
    target in an ordinary `FunctionDef.args` parameter slot.
  - `def astichi_params(...): pass` and
    `async def astichi_params(...): pass` supply parameter payloads.
  - Build emits internal `@astichi_insert(name, kind="params", ref=...)`
    wrappers in pre-materialized source; final materialize consumes them into
    clean signatures.
  - Duplicate final parameter names reject instead of being repaired by
    hygiene; inserted parameters become target-function bindings before body
    boundary markers and hygiene run.
  - Real `def` / `async def` sites open normal Python function scopes:
    parameter names are function-scope bindings and hygiene must not rename
    them to repair a signature; body-local collisions rename away from the
    parameter binding.
- Implemented elif clause targets:
  - `elif astichi_elif(name): pass` declares a mandatory, multi-add clause
    target in a real `if` / `elif` chain.
  - `def astichi_elif(): ...` supplies one generated branch; after optional
    prefix boundary markers, the function body must contain exactly one
    `if`, whose test/body become the generated `elif` test/body.
  - Build emits internal
    `@astichi_insert(name, kind="elif", ref=..., order=...)` shells as
    siblings of the owning chain. The `ref=` path identifies source
    provenance, not target matching.
  - Materialize validates matched clause shells, runs hygiene with each shell
    as a fresh Astichi scope, right-folds generated branches into the chain,
    strips the shells, and rejects unresolved targets.
  - Descriptor/inventory support is live: `ELIF_CLAUSE`, `hole.elif`,
    `production.elif`, `ComposableHole.add_policy is MULTI_ADD`, and
    `ComposableHole.when_empty is REJECT_EMPTY`.
- Managed Python import support is implemented:
  - `astichi_pyimport(module=..., names=(...))` declares managed
    `from module import name` bindings. `names=` must be a non-empty tuple of
    bare identifiers.
  - `astichi_pyimport(module=..., as_=alias)` declares managed plain imports.
    `astichi_pyimport(module=os)` is valid for a single-segment module; dotted
    plain imports require `as_=`.
  - `module=` accepts absolute dotted `Name` / `Attribute` paths and externally
    bound dotted strings via `astichi_ref(external=...)`.
  - Markers are valid only in the contiguous top-of-Astichi-scope statement
    prefix. That prefix may interleave direct statement-form
    `astichi_bind_external`, `astichi_import`, `astichi_keep`, and
    `astichi_export`.
  - Pyimport locals are real local bindings for name analysis and hygiene.
    Collisions are renamed through the same hygiene path, and final imports use
    Python alias syntax when needed.
  - Final materialize strips pyimport markers/carriers and emits ordinary
    Python imports at module head after a module docstring and ordinary
    `from __future__ import ...` statements.
  - Staged block and expression inserts preserve pyimport metadata. Expression
    payloads use internal `astichi_insert(..., pyimport=(...))` metadata before
    final stripping.
  - Child scopes can explicitly read an enclosing pyimport local with
    `astichi_import(..., outer_bind=True)` or
    `astichi_pass(..., outer_bind=True)`. Explicit `astichi_export(...)`
    publishes a pyimport local through normal export semantics.
  - Same-scope `name__astichi_arg__` is not automatically satisfied by a
    pyimport local; bind the arg explicitly or use the imported local name.
  - Ordinary Python `import` / `from ... import ...` statements support
    `__astichi_arg__` suffixes in import module strings, imported symbol names,
    and aliases, including relative `from .module__astichi_arg__ import ...`
    forms.
- Comment marker support is implemented:
  - `astichi_comment("...")` is a statement-only, literal-string marker for
    generated comments. It has no port, hygiene, descriptor, or runtime
    semantics.
  - ordinary `emit()` preserves comment markers for marker-bearing round trip.
  - `materialize()` strips comment markers for executable ASTs and inserts
    `pass` if stripping would empty a non-module suite.
  - `emit_commented()` is the narrow final-source surface: it materializes with
    comment preservation, renders preserved markers as same-indentation `#`
    comments, and does not accept a provenance option.
  - comment payloads replace exact `{__file__}` and `{__line__}` substrings
    only; other braces pass through. Source files are carried on private
    `_astichi_src_file` AST metadata attached during `compile(...)` and
    propagated by `copy_astichi_location(...)`.
- Defaulted block-hole support is implemented:
  - `with astichi_hole(name) as astichi_fallback:` declares a block insertion
    target with an authored fallback suite. The sentinel name
    `astichi_fallback` is required to distinguish the marker form from
    ordinary legal `with` statements.
  - The whole `with` statement is the hole. Build may attach normal block
    inserts to `name`; materialize lowers a filled site to the ordinary
    block-hole/insert flattening path and discards the fallback.
  - If no local insert shell targets the site, materialize lowers the fallback
    suite in place and then recognizes/validates markers inside the selected
    fallback. Discarded fallback contents remain branch-inactive.
  - Both lower engines retain dormant external/identifier binding sites for
    `AssemblyScope` wiring before selection. Python compile-time demand ports
    remain branch-inactive; explicit bindings are accepted by `bind()` and
    `bind_identifier()` for adapter builds too. Replacing a fallback still
    discards its unbound contents. The `defaulted_hole_bindings.py` golden
    covers this path, including binding sites nested in ordinary control flow.
  - `astichi_pyimport(...)` is rejected inside fallback suites, because managed
    imports must remain top-of-Astichi-scope declarations.
- Implemented V2 work:
  - V2 Phase 1 external bind is complete.
  - V2 Phase 2 loop unroll: `2a`–`2e` complete. Phase 2 gate closed.
  - V2 Phase 3 polish has not started.
  - Identifier cluster `005` `5a` complete: the legacy `__astichi__` suffix
    and `astichi_definitional_name` call form are retired; new class/def
    suffix markers `__astichi_keep__` (hygiene directive, strip pass after
    hygiene) and `__astichi_arg__` (IDENTIFIER-shape demand port + gate
    before hygiene) are live.
  - Identifier cluster `005` `5b` complete: suffix recognition widened to
    `ast.Name` (Load/Store/Del) and `ast.arg` occurrences on top of
    class/def names; the arg gate and keep-strip pass scan the same
    surface; per-logical-slot port merging via the existing demand-port
    collapse by stripped name.
  - Identifier cluster `005` `5c` + `5d` complete: arg-resolver pass in
    materialize (runs after the gate, before hygiene) atomically
    substitutes every occurrence of a resolved slot; post-strip invariant
    asserts no `__astichi_arg__` survives. Public surface includes
    `astichi.compile(source, *, arg_names=..., keep_names=...,
    source_kind=...)`,
    `BasicComposable.bind_identifier(**names)`,
    `BasicComposable.with_keep_names(...)`, and
    `builder.add.<Name>(piece, *, arg_names=..., keep_names=...)`.
    Target-adder overlays are now edge-local:
    `builder.<Target>.<hole>.add.<Name>(..., arg_names=..., keep_names=..., bind=...)`
    specializes only that additive edge and does not mutate the registered
    instance record. Strict Astichi scope isolation is implemented.
    `wire_identifier(...)` on builder slot handles remains deferred;
    `ast.Attribute` identifier-slot positions are deferred until a concrete
    consumer appears. Issue 005 scope complete.
- Test status as of 2026-05-22:
  - full suite: `749 passed`
  - Python-version matrix: 3.12 PASS, 3.13 PASS, 3.14 PASS, 3.15 PASS
  - strict scope isolation is a contract, not a gap (§5.4, §9.3)
- Current next concrete action:
  - Treat Phase 2 unroll, the 005 identifier cluster, 006 cross-scope
    threading, V3 call-argument payloads, and V3 parameter holes as
    implemented.
  - The no-enum semantic singleton refactor is implemented for port placement,
    mutability, origins, marker contexts, call-argument regions, source kind,
    hygiene mode/roles, binding occurrence kind, and insert metadata kind.
    Implementation logic should use semantic methods such as
    `port.is_external_bind_demand()` and `marker.context.is_call_context()`
    rather than string-tag comparisons. Existing public/source boundary
    strings such as `source_kind="authored"` and emitted
    `kind="params"` metadata remain accepted and are normalized at the
    boundary.
  - The descriptor API is inventory-backed current public behavior. See §3.4.
  - Inventory and the experimental assembler-scope helpers are current
    implemented behavior. See §3.5.
  - Source-only builder definitions and the build resolver are not implemented;
    `dev-docs/proposals/AtichiBuildResolverProposal.md` remains an unimplemented
    proposal, not authoritative behavior.
  - Keep new behavior reflected in this summary, `docs/reference/`, snippets,
    and goldens. Do not maintain archived specs/plans as active docs.
  - Remaining work is polish/deferred surface area: Phase 3 cleanup,
    `wire_identifier(...)` shorthand if still wanted, `ast.Attribute`
    identifier-slot coverage when a concrete consumer exists, and any desired
    hard-error gate for unresolved implied/free names.

## 2. Governing principle and non-negotiable rules

### 2.1 Governing composition model

Astichi composes Python source at build time. Composition is recursive and may
remain partial.

The governing rule is:

- every input to a piece is in one of three states:
  - undefined: supply me from outside
  - defined: I have this; do not isolate me from it
  - free: neither; hygiene manages it
- markers exist to enumerate those states
- a state without a marker is an undocumented affordance
- a marker without a state is dead weight
- both are bugs

This is the framework behind the identifier-shape and cross-scope work:

- Issue 005 fills in the within-scope identifier state grid
- Issue 006 fills in the boundary crossings between Astichi scopes
- Issue 004 is the soundness gate that rejects silent crossings or silent
  undefined state

### 2.2 Non-negotiable rules

These are the rules that should not be re-litigated during implementation.

- Source is authoritative.
  - If emitted source is edited, the edited source wins.
  - Provenance may restore AST/source-location information only.
  - Provenance must not carry holes, binds, inserts, exports, builder graph
    state, or hidden semantic payloads.
- Emitted source must remain valid Python.
- Marker arguments are identifier-like references, not string literals.
- The builder is additive-first.
  - No replacement semantics.
  - No deep descendant traversal.
  - No optional-offer semantics.
- The fluent builder is a DSL over a plain raw API.
  - Every fluent operation should have a raw equivalent.
- Hygiene runs once, inside `materialize()`, when markers are in final
  position.
- A recognized marker with no consumer is a bug.
  - Reject it at the materialize gate rather than silently tolerating it.
- Preserve lexical keep semantics.
  - `astichi_keep(name)` means that spelling is pinned and must not be renamed.
- Scope isolation is strict.
  - Every Astichi scope owns its own lexical name space.
  - Cross-scope wiring is explicit: `astichi_import` / `astichi_pass`
    / `astichi_export`, or the builder-level `arg_names=` /
    `keep_names=` / `builder.assign`.
  - Free-name references inside a shell that are not wired across the
    boundary are local to that shell. Astichi does not guess.
  - See §5.4 for the full contract.
- Pre-materialize `emit()` and `materialize()` have different contracts.
  - pre-materialize `emit()` preserves markers and supports marker-bearing
    round-trip via `emit()` -> `compile()`
  - `materialize()` closes hygiene, strips executable-only markers, and rejects
    unresolved mandatory state
- `materialize().emit(provenance=False)` must be executable Python with no
  surviving marker call sites
- `emit_commented()` is a peer final-output surface to `materialize()`: it
  renders `astichi_comment(...)` markers as real Python comments and does not
  add Astichi provenance
- Native compilation may defer its Python AST. AST-based materialization must
  resolve that template before traversing it, preserve its source-file metadata,
  and never treat the private placeholder as generated output. Consumers that
  need executable ASTs use `to_executable_ast()`, not the internal compile tree.
- Native statement-body addressing covers functions/classes, conditional and
  loop bodies/else suites, synchronous/asynchronous context managers,
  `try`/`except`/`else`/`finally`, `except*`, and match-case bodies. Read and write
  navigation share statement-suite helpers; direct-native insertion regressions
  ensure a secondary Python-tree materializer cannot hide missing traversal.
- Required parameter holes must reject when unfilled. Native finalization must
  not delete unresolved `__astichi_param_hole__` parameters and thereby certify
  an incomplete function signature. This is separate from optional annotation
  holes, whose documented zero-contribution behavior removes the annotation.
- Implementation stays layered.
  - `frontend -> lowering -> hygiene -> model -> builder -> materialize -> emit`
- Do not store absolute filesystem paths in committed docs/config/examples/tests.

## 3. Public surface that exists today

### 3.1 Compile

`astichi.compile(source, file_name=None, line_number=1, offset=0)`

- Parses source into a composable.
- Uses ghost-padding rather than AST line-number rewriting:
  - prepend `line_number - 1` newlines
  - prepend `offset` spaces only for single-line snippets
- If the single-line offset causes `IndentationError`, parse again without the
  column padding.
- Returns a `FrontendComposable`, which is also a `Composable`.

This behavior is locked. Do not replace it with post-parse AST walks to rewrite
locations.

### 3.2 Build

`astichi.build() -> BuilderHandle`

- `builder.add.A(comp)` registers root instance `A`.
- `builder.define.A(comp)` registers source-only instance `A`; it can be used as
  an edge source or intermediate target, but it is not an output root unless a
  live root reaches it.
- `builder.add.Step[i](comp)` registers indexed family members such as
  `Step[0]`, `Step[1]`, ... as distinct root instances under one stem.
- `builder.A` returns a handle for a registered root; **`A` is the stable graph
  id** (not a hygiene output name from inside a piece).
- If a stem has indexed family members and no base instance of the same stem,
  `builder.Step[i]` selects that family member for later wiring; after
  selection it behaves like an ordinary root instance handle.
- `builder.A.slot.add.B(order=0)`, `builder.A.slot[i, ...]` — additive wiring and
  indexed hole paths. On the target-adder surface, `arg_names=` /
  `keep_names=` / `bind=` are edge-local overlays, not mutations of the
  registered source instance.
- `builder.Root.slot.add.Step[i](...)` wires one indexed family member as the
  source instance for that edge.
- `builder.assign.<Src>… .to().<Dst>…` — cross-instance boundary wiring. The
  fluent chain can carry **ref paths** into nested insert shells (`AssignBinding`
  `source_ref_path` / `target_ref_path`), not only `Src` / `Dst` at the root.
- Data-driven named equivalents are available for fluent operations:
  `builder.add("Root", comp)`, `builder.define("Step", comp)`,
  `builder.instance("Root").target("slot").add("Step")`,
  `builder.target(root_instance="Root", target_name="slot", ...)`, and
  `builder.assign(source_instance=..., inner_name=..., target_instance=..., outer_name=...)`.
  The named API uses the same graph records and validation semantics as the
  fluent API, and is the intended surface for generated mappers.
- `builder.define("Step", piece, indexes=(2,), arg_names=..., keep_names=...)`
  is the source-only named equivalent of `builder.define.Step[2](...)`.
- `builder.add("Step", piece, indexes=(2,), arg_names=..., keep_names=...)`
  is the named equivalent of `builder.add.Step[2](...)`.
- `builder.instance("Step", indexes=(2,))` selects indexed family members by
  data rather than by attribute/index syntax.
- `InstanceHandle.target(name)`, `TargetHandle.target(name)`, and
  `TargetHandle.index(*indexes)` are the named path-walk equivalents of
  fluent `.<name>` and `[i]` target chaining.
- `target.add("Step", indexes=(2,), order=..., arg_names=..., keep_names=...,
  bind=...)` is the named equivalent of
  `target.add.Step[2](...)`; `arg_names`, `keep_names`, and `bind` remain
  edge-local overlays.
- `builder.assign(...)` accepts `source_ref_path` and `target_ref_path` data
  directly and creates the same `AssignBinding` as the fluent
  `builder.assign.<Src>...to().<Dst>...` chain.
- Leading-underscore instance and target names are available through explicit
  named calls such as `builder.add("_Root", piece)` and
  `builder.instance("_Root").target("_slot")`; fluent attribute access still
  rejects leading underscores.
- `builder.target(...)` also accepts descriptor target data:
  `builder.target(hole.with_root_instance("Root"))` or a resolved
  `TargetAddress`. Unresolved descriptor addresses reject.
- `builder.build()` merges the graph to one composable.
- `builder.to_executable_ast(cache=GeneratedAstCache(...), unroll="auto")`
  returns a caller-owned executable AST and can opt into the trusted local
  generated-AST cache; cache hits bypass `build_merge`.
- Build resolution starts from root-capable `builder.add` instances, follows
  edges through source-only definitions, and filters unused `builder.define`
  palette entries out of validation, inventory, materialization, provenance,
  and output.

**Merge ordering:** lower `order` inserts first; equal `order` uses first-registered
edge first.

**Indexed family rule:** a stem is either a base instance (`Step`) or an
indexed family (`Step[i]`), never both. Mixing the two rejects so `builder.Step`
and `builder.Step[i]` stay unambiguous.

**Names vs graph identity:** ref paths key off **composition structure** in the
graph. **Lexical** names in emitted Python can still be renamed by hygiene. For
multi-stage pipelines that must not depend on emitted spellings or on treating a
raw AST path string as the only long-lived id, **deferred: aliases** — bind a
stable logical name to a fully qualified build reference (instance + ref path +
role) that survives a `build()` stage.

### 3.3 Composable

Abstract surface:

- `emit(provenance: bool = True) -> str`
- `emit_commented() -> str`
- `to_executable_ast() -> ast.Module`
- `materialize() -> Composable`
- `describe() -> ComposableDescription`

Concrete carrier:

- `BasicComposable`
  - immutable dataclass
  - fields: `tree`, `origin`, `markers`, `classification`,
    `demand_ports`, `supply_ports`, `inventory`, `bound_externals`,
    `arg_bindings`, `keep_names`
  - method: `bind(mapping=None, /, **values) -> BasicComposable`

### 3.4 Descriptor API

`Composable.describe()` is the stable public self-description surface for
data-driven composition. It returns immutable descriptor value objects and does
not expose the builder graph as the primary API.

Public package exports:

- `ComposableDescription`
- `ComposableHole`
- `TargetAddress`

Additional descriptor classes are exported from `astichi.model` for advanced
typing and tooling:

- `AddPolicy`, `SINGLE_ADD`, `MULTI_ADD`
- `PortDescriptor`
- `HoleDescriptor`
- `ProductionDescriptor`
- `ExternalBindDescriptor`
- `IdentifierDemandDescriptor`
- `IdentifierSupplyDescriptor`

Descriptor semantic fields use behavior-bearing singleton/value objects, not
enums or passive string tags:

- `MarkerShape`
- `PortPlacement`
- `PortMutability`
- `PortOrigin` / `PortOrigins`
- `AddPolicy`
- `Compatibility`

Diagnostic/source names remain strings where they are actual identifiers or
addresses (`name`, `target_name`, `root_instance`, etc.).

`ComposableDescription` fields:

- `holes`: additive target holes only
- `productions`: things this composable can add to compatible holes
- `demand_ports` / `supply_ports`: stable public port descriptors
- `external_binds`: `astichi_bind_external(...)` value demands
- `identifier_demands` / `identifier_supplies`: explicit identifier wiring
  surfaces with descendant `ref_path`

`Composable.describe()` delegates to an inventory descriptor adapter. Descriptor
sections are projected from immutable inventory records:

- holes
- aggregate demand and supply ports
- external binds
- identifier demand/supply descriptors
- production descriptors

`BasicComposable.demand_ports` and `BasicComposable.supply_ports` remain as
internal model fields for validation, bind operations, lowering, and inventory
construction. They are not the descriptor source of truth.

Convenience methods:

- `holes_named(name) -> tuple[ComposableHole, ...]`
- `single_hole_named(name) -> ComposableHole`
- `productions_compatible_with(hole) -> tuple[ProductionDescriptor, ...]`

`ComposableHole` describes one additive target:

- `name`: authored target name
- `descriptor`: `HoleDescriptor`
- `address`: `TargetAddress`
- `port`: `PortDescriptor`
- `add_policy`: `SINGLE_ADD` or `MULTI_ADD`
- `has_default`: true for defaulted block holes
- `when_empty`: clause empty policy for `ELIF_CLAUSE` holes; ordinary holes use
  `None`

`TargetAddress` is the data-driven builder address:

- `root_instance: str | None`
- `ref_path: tuple[str | int, ...]`
- `target_name: str`
- `leaf_path: tuple[int, ...]`

`root_instance=None` is valid descriptor metadata, but not executable builder
input. Resolve it with `hole.with_root_instance("Root")` or
`hole.address.with_root_instance("Root")` after registering the composable.
`builder.target(...)` accepts either a `TargetAddress` or a `ComposableHole`
directly and rejects unresolved addresses. Keyword overrides are accepted only
when they match the descriptor address.

Descriptor addresses use the same build paths as builder target validation.
For built/staged composables, prefixed inventory build paths become the
descriptor `ref_path`, so a hole inside `Pipeline.Root.Inner.slot` is described
as `ref_path=("Root", "Inner")`, `target_name="slot"`.

Unrolled holes currently describe the source-visible synthetic name rather than
reverse-projecting to `leaf_path`. For example, `slot__iter_0` is exposed as
`TargetAddress(target_name="slot__iter_0", leaf_path=())`. Reverse-projecting
that to `target_name="slot", leaf_path=(0,)` is intentionally not implemented:
the AST does not distinguish a generated `slot__iter_0` from an authored hole
with the same spelling unless Astichi later retains unroll provenance or
reserves `__iter_<n>` target suffixes.

Add policy mapping:

- block holes: `MULTI_ADD`
- defaulted block holes: `MULTI_ADD`
- positional variadic holes (`*astichi_hole(...)`): `MULTI_ADD`
- named variadic holes (`**astichi_hole(...)` / dict expansion): `MULTI_ADD`
- parameter holes: `MULTI_ADD`, still subject to final signature validation
- scalar expression holes: `SINGLE_ADD`
- identifier demands and external binds are not additive holes

Production descriptors mirror current materialize/build behavior and are backed
by inventory production records:

- ordinary non-payload snippets expose block productions
- implicit expression snippets expose expression productions
- `astichi_funcargs(...)` payloads expose expression-family productions and
  compatibility is region-aware for `*` and `**` targets
- payload-local `astichi_import(...)` / `astichi_export(...)` directives inside
  `astichi_funcargs(...)` use reserved keyword carriers
  `__astichi_ph_{N}__=...`; `_=` is not supported
- `astichi_params(...)` payloads expose parameter productions
- `astichi_export(...)` exposes identifier supply descriptors, not additive
  productions
- `astichi_bind_external(...)` exposes external value demands, not productions

Production inventory record kinds are:

- `production.block`
- `production.expression`
- `production.funcargs`
- `production.supply`

Composable-surface production records use build path `.`. Occurrence resources
inside built/staged graphs use concrete build paths such as `Root` or
`Root/Step`. This prevents a nested source occurrence's production surface from
being mistaken for the future-builder surface of the built composable.

Compatibility helpers are planning aids. Build/materialize remains
authoritative and still performs final shape, payload, duplicate-keyword,
signature, hygiene, and unresolved-demand validation.

Identifier wiring descriptors intentionally reuse the existing named
`builder.assign(...)` API:

```python
builder.assign(
    source_instance="Step",
    source_ref_path=source.ref_path,
    inner_name=source.name,
    target_instance="Root",
    target_ref_path=target.ref_path,
    outer_name=target.name,
)
```

No `AssignAddress` object exists today.

### 3.5 Inventory, path matching, and assembler-scope helpers

`BasicComposable.inventory` is the immutable map-backed discovery surface used
by descriptors and experimental assembler tooling.

Inventory records include:

- a record id such as `#1`; build merges prefix copied records with the build
  path, such as `Root/#1` or `Root/Step/#1`
- `build_path`: builder identity, e.g. `Root/Step`
- `code_owner`: logical Python owner path, e.g. `GeneratedClass/run`
- `name`: logical resource name with Astichi suffixes stripped
- `kind`: boundary string such as `hole.block`, `external.bind`,
  `identifier.demand`, or `production.block`
- `locator`: structural AST path to the located node
- `payload`: semantic data for descriptor reconstruction and compatibility
- optional `source_location`: logical source file and line for diagnostics

Inventory maps store record ids, not records:

- `resource_map`: all discovered resource names, including productions
- `port_map`: port-like resources and production ports
- `hole_map`: additive and parameter holes
- `identifier_map`: identifier demands and supplies
- `production_map`: production surfaces such as `__block__`, `__expr__`, and
  `__funcargs__`

`str(inventory)` / `repr(inventory)` is the stable test/diagnostic snapshot.
The `records:` section always prints; non-empty maps print one logical name per
line.

Resolved external binds and identifier demands are removed from rebuilt
inventory when the operation can remove them precisely. Build-time edge overlays
remove resolved occurrence records from the built composable inventory without
mutating the registered source instance inventory.

`astichi.pathmatch.matches_path(selector, path)` is the independent path
selector helper used by assembler candidate lookup. Selector parts are literal
build/code-owner names or one of:

- `.`: exactly one non-empty path component
- `?`: zero or one component
- `*`: zero or more components
- `+`: one or more components

`astichi.assembler` is an experimental high-level helper over the current
builder and inventory APIs. It is implemented, but it is not the full future
YIDL assembler contract.

The top-level `astichi.assembler` export surface is intentionally limited to
the documented scope helper APIs used by YIDL. The old generic
`astichi.assembler.client`, `AssemblyRunner`, and
`astichi.assembler.production` adapter surface was removed during the
performance refactor API-pruning checkpoint because no YIDL/runtime caller used
it. Low-level candidate/resource implementation classes remain in
`astichi.assembler.scope` for the current YIDL route-through, but they are
adapter surfaces for the lower-engine refactor rather than stable top-level
public exports.

Current assembler helper surface:

- `AssemblyScope(astichi.build())`: wraps a builder and refreshes
  lower-backed assembly state after each applied candidate
- `as_composable(composable, build_name=..., build_index=None, order=0)`:
  wraps a composable resource for compatible hole insertion; `build_index=1`
  creates the concrete builder instance name `Name[1]`, and tuple indexes
  create names such as `Name[1,2]`
- `as_external_value(value)`: wraps a value for `astichi_bind_external(...)`
- `as_identifier(identifier)`: wraps a Python identifier spelling for
  identifier-demand resolution
- `scope.find_candidates(resource, name=None, build_match=None,
  owner_match=None)`: returns compatible candidate applications from lower
  indexes using literal names plus `pathmatch` selectors
- `find_candidates_in_inventory(inventory, resource, name=None,
  build_match=None, owner_match=None)`: private compatibility/debug adapter for
  already-projected inventories; this is not the YIDL or Astichi success path
- `require_one(candidates)`: returns the only candidate or raises a diagnostic
  listing candidate demand/resource lines, including build path, code owner,
  source location where available, and locator
- `scope.apply(candidate)`: updates lower state using the selected candidate;
  legacy builder graph mutation is deferred until an adapter fallback build is
  requested

The performance refactor has an internal lower-engine skeleton under
`astichi.lower_engine`. The skeleton owns engine-scoped handles, template
records, locators, occurrences, edges, overlays, record state, and
materialization-plan snapshot data. Its first route-through is compile-side
metadata only: `astichi.compile(...)` and composable rebuild paths register the
existing inventory as a lower template and store an internal `_lower_template`
binding on `BasicComposable`. That binding carries the registered template
handle, record specs, current surface-bundle signature, and dynamic surface
handles. Lower template bindings can now be imported into a shared destination
`LowerEngine` through `LowerTemplateCache`, rebinding dynamic surface handles
from stable surface keys. The facade also exposes explicit artifact-copy
helpers for template AST, executable AST, and rendered source. `AssemblyScope`
now maintains lower occurrence state for `add(...)`, composable applies, and
overlay-shaped external/identifier applies. That lower state is exposed through
`scope.lower_structural_snapshot()` for structural goldens and diagnostics, and
`scope.project_lower_inventory()` provides the slow debug projection back to
the existing `Inventory` shape. `scope.find_candidates(...)` queries lower
indexes directly for composable, external-value, and identifier resources while
returning the current candidate objects for compatibility. YIDL and Astichi
success-path tests use that scope method; the standalone
`find_candidates_in_inventory(...)` helper is private and preserved only for
already-projected inventory debug/compatibility checks. Lower state is now the
source of final materialization for the migrated surface suite.
`scope.inventory` reads through the
lower debug projection rather than the legacy `_inventory` cache; callers that
use it are intentionally on the slow compatibility path. The old
`_replace_occurrence_inventory` projection is no longer called by the scope
add/apply path; lower template records carry the projection payload needed for
debug inventory output. External value applies are lower overlays during
`scope.apply(...)`; they are flushed to the temporary builder adapter only at
`scope.build(...)`, so external apply no longer triggers a composable rebuild.
Identifier applies are also lower overlays during `scope.apply(...)`; lower
candidate lookup and the slow inventory projection compare selectors against an
overlay-resolved visible-name view, so later selectors can target resolved
owners such as `GeneratedClass` and `run` without eager AST rewrites.
Identifier bindings are flushed to the temporary builder adapter at
`scope.build(...)`. The lower engine can now construct a deterministic
materialization plan through `scope.lower_materialization_plan()`. That plan
contains operation-stream entries for composable edges and external/identifier
overlays plus a minimal hygiene gate stream, and it is snapshot-tested as lower
structural data. `scope.lower_materialize()` can explicitly materialize the
current expression-insert, ordinary block-insert, unfilled defaulted-block
fallback, simple parameter-insert, simple variadic call-argument insert,
simple elif-clause insert, and static managed-pyimport plus simple boundary
import/pass/export and
external/identifier overlay subset without calling builder merge. The lower
path also owns the simple keep-name/collision subset: marker-only
`astichi_keep(...)` calls are stripped after materialization, and direct block
payload locals that collide with names already bound in the target scope are
renamed deterministically unless the source explicitly keeps them. The lower
materializer now walks occurrence trees bottom-up, so nested YIDL production
roots materialize before their parent splice. It also supports sequence-star
holes such as tuple/list `*astichi_hole(...)` splices and falls back from stale
parameter locators to the unique live parameter-hole function when prior lower
rewrites have shifted template paths. Lower-built final artifacts are marked as
already materialized so `to_executable_ast()` clones the lower result instead
of re-running the legacy hygiene/materialization pass. Unsupported surfaces
outside the migrated subset still use a counted adapter fallback.
`scope.build(...)` now selects that lower path automatically when the lower
result has no unresolved Astichi demand ports after materialization. Ordinary
implied Python free-name demands may remain.

The remaining Python refactor is broken into roll-build checkpoints in
`dev-docs/perf-refactor/RemainingRollBuildPlan.md`. That plan starts after
`perf-refactor/slice-10b`, finishes the Python lower-engine route through Slice
13, and includes the gated native library component roll-build after the
post-Python profile gate. A transient lower differential harness now lives in
`tests/test_lower_engine_differential_harness.py`; it compares lower candidate
lookup with the projected-inventory compatibility adapter for named fixtures
and snapshots final builder-adapter output in a structural golden subdirectory.
It covers block, defaulted-block fallback, expression, parameter, variadic
call-argument insertion, elif, static pyimport, boundary import/pass/export,
external overlay, identifier overlay, keep/collision hygiene, and
single-add satisfaction fixtures. For
lower-supported fixtures it also records lower-source output. Delete it once
lower materialization is
authoritative enough that the adapter comparison is no longer useful.

The Slice 13c YIDL lifecycle import profile uses
`docs/validation/perf/yidl_lifecycle_import_baseline.py`. The current 8-class
`pyrolyze.runtime.context_lcm` workload has zero `build_merge`,
`builder_adapter_mutation`, and `lower_materialization_adapter_fallback` counts
on the Astichi side. The same profile records YIDL runtime counters separately:
904 edge calls, 628 contribution selections, 68 no-match selections, 560
contribution applications, and zero empty-resource no-ops in the measured run.
Representative wall time is about 0.8 seconds, with about 0.67 seconds in YIDL
assembly, 0.04 seconds in final AST materialization/export, and about 0.08
seconds combined in Astichi lower candidate lookup plus scope apply.

Parameter-hole materialization is represented in lower operation and hygiene
streams, has a structural plan golden, and final lower materialization supports
the simple parameter-payload subset. Parameter payloads that still need marker
resolution remain on the adapter path until the lower materializer owns that
surface.

Variadic call-argument materialization is represented in lower operation and
hygiene streams, has a structural plan golden, and final lower materialization
supports simple starred and double-starred argument holes. Payloads that need
payload-local boundary directives or broader duplicate-key diagnostics remain
on the adapter path until the full lower materialization gate owns that
surface.

Native argument insertion resolves the immediate argument/element slot, not an
ancestor call's slot. It supports tuple argument holes on either side of a
comparison and dict-display spread holes, including inside keyword values.
Dict-display inserts preserve ordered keys, values, and nested unpacking.

Elif-clause materialization is represented in lower operation and hygiene
streams, has structural plan goldens, and final lower materialization supports
simple `def astichi_elif(): if ...` payloads plus payload-prefix boundary
imports that resolve against the target scope. Elif payloads that require
broader hygiene still use the adapter path until the full lower
materialization gate owns that surface.

Defaulted block-hole fallback selection is represented in lower operation
streams with an explicit fallback capture and structural plan golden. Filled
defaulted block holes use the same lower block-splice operation as ordinary
block holes; unfilled defaulted holes now materialize their fallback suites on
the lower path.

Managed pyimports are represented in lower hygiene streams and have structural
plan goldens. Final lower materialization supports static module imports and
simple module-scope collision renaming, with the import spelling pinned and the
colliding local binding renamed deterministically. Dynamic module refs and
source-payload boundary interactions still use the adapter path until the full
lower materialization gate owns that surface.

`AssemblyScope.apply(...)` no longer mutates the builder graph for composable
edges on the lower hot path. Composable applies update lower state and queue
the legacy builder mutation; the queue is flushed only if an adapter fallback
build is requested, such as an explicit `unroll=True` adapter build. Lower
selected builds therefore avoid builder add/target mutation cost while keeping
the compatibility fallback available.

Boundary import/pass/export markers are represented as lower hygiene strip
operations and have a structural plan golden. Final lower materialization
supports simple block payload boundary markers when the imported/passed names
can be resolved against the target scope or are explicitly bound; broader
cross-scope diagnostics remain on the adapter path until the full hygiene
slice.

Keep-name and simple collision decisions are represented in lower hygiene
streams through `keep_name` and `rename_if_collides` operations and have a
structural plan golden. Final lower materialization strips simple keep markers
and renames direct block-local collisions away from target-scope bindings;
source payloads that pin a colliding name still use the adapter path until the
lower diagnostic gate owns the full unrepairable-collision surface.

The lower engine also has an internal surface registry shell. It registers a
canonical surface bundle, assigns engine-owned dynamic handles for surfaces,
operations, and patterns, snapshots stable keys rather than handle ids, and
evaluates compatibility through callback-free shape descriptors. Current
registry coverage includes a minimal expression-hole bundle golden, a current
Astichi pattern catalog golden, and focused handle/diagnostic tests. Current
Astichi scanners are enumerated in the catalog but are not migrated yet.
Dormant future templates for match/case, exception handlers, loop/try
else/finally, and with-item insertion are registered disabled in a separate
catalog golden to prove those surfaces can receive handles without changing the
core lower-engine API.

The native AST probe is tracked under `native_probe/`. It is a Rust/PyO3 module
using `rustpython-parser` that parses without the GIL, keeps a native parser
tree inside its probe `LowerComposable`, and copies to CPython `ast` objects
only through explicit artifact APIs. It currently verifies all Astichi
`tests/data/gold_src/*.py` fixtures through native parse, conversion, and
`compile(...)` validation, but it is not selected by production Astichi APIs.

### 3.6 Emit, materialize, and provenance contract

Current implementation reality:

- pre-materialize `emit()` preserves markers and is intended to recompile into a
  structurally equivalent composable
- `materialize()` strips/realizes the executable marker surface and closes
  hygiene
- `emit_commented()` runs the materialize pipeline with comment preservation,
  renders preserved `astichi_comment(...)` statement markers as `#` comments,
  and returns source without provenance
- `to_executable_ast()` runs the executable materialize pipeline and returns a
  fresh caller-owned AST suitable for `compile(tree, ..., "exec")`
- `GeneratedAstCache` is an opt-in trusted-local cache for builder
  `to_executable_ast(...)` results. Its key is a JSON-compatible checked hash
  over Python/cache compatibility, finalization policy, graph wiring, source
  ASTs, logical origins, edge overlays, and source-only/root-capable placement.
- `materialize().emit(provenance=False)` is expected to be runnable Python
- `emit(provenance=True)` appends one trailing comment:
  - `# astichi-provenance: <payload>`
- round-trip helpers already exist in `src/astichi/emit/api.py`
- comment form is the tested implementation reality

## 4. Marker surface: current status

| Marker / surface | Status | Notes |
|---|---|---|
| `astichi_hole(name)` | implemented | Demand port. Shape inferred from AST position. |
| `with astichi_hole(name) as astichi_fallback:` | implemented | Defaulted block hole. Filled sites discard the fallback; unfilled sites lower the fallback suite during materialize. |
| `@astichi_insert(name, order=...)` | internal/emitted | Block-form supply metadata. Must match a hole. Rejected by default authored `compile(...)`; only accepted with `source_kind="astichi-emitted"`. |
| `astichi_funcargs(...)` | implemented | Authored call-argument payload surface. Lowered through generated internal placement wrappers. |
| `astichi_insert(name, expr)` | internal/emitted | Generated placement metadata for expression targets. Rejected by default authored `compile(...)`; only accepted with `source_kind="astichi-emitted"`. |
| `name__astichi_param_hole__` | implemented | Function-parameter insertion target. Valid only on ordinary function parameters. |
| `def astichi_params(...): pass` / `async def astichi_params(...): pass` | implemented | Authored parameter payload surface. Body must be empty-equivalent. |
| `@astichi_insert(name, kind="params", ref=...)` | internal/emitted | Parameter placement metadata. Rejected by default authored `compile(...)`; consumed before final hygiene. |
| `astichi_keep(name)` | implemented | Pins lexical spelling; stripped during materialize. |
| `astichi_export(name)` | implemented | Supply-side export; stripped during materialize. |
| `astichi_bind_external(name)` | implemented | External literal bind demand. |
| `astichi_for(domain)` | implemented | Compile-time loop domain for `build(unroll=...)`; supports literal tuples/lists, literal `range(...)`, and bind-fed literal domains. |
| `astichi_pyimport(module=..., names=(...))` / `astichi_pyimport(module=..., as_=...)` | implemented | Managed Python import marker. Valid only in a top-of-Astichi-scope statement prefix. Materialize emits ordinary imports at module head after docstring/future imports. Expression-prefix carriers are implemented through internal expression-insert metadata. |
| `astichi_comment("...")` | implemented | Statement-only generated-comment marker. `emit()` preserves it, `materialize()` strips it, and `emit_commented()` renders it as same-indentation `#` comments. Payloads replace only exact `{__file__}` and `{__line__}` substrings. |
| `astichi_bind_once(name, expr)` | rejected | Reserved and obsolete; use ordinary Python assignment for single-evaluation reuse. |
| `astichi_bind_shared(name, expr)` | rejected | Reserved and obsolete; use enclosing Python state plus boundary wiring for shared state. |
| `name__astichi__` / `astichi_definitional_name` | retired | Not a supported marker surface. Use `__astichi_arg__`, `__astichi_keep__`, or explicit boundary wiring. |

Important distinction:

- `recognized` does not mean `semantically complete`
- do not build new features on top of recognized-only markers as if they are
  finished surface area

Current shape vocabulary in code:

- `SCALAR_EXPR`
- `BLOCK`
- `IDENTIFIER`
- `POSITIONAL_VARIADIC`
- `NAMED_VARIADIC`
- `PARAMETER`

Archived parameter-hole design and implementation notes:

- `dev-docs/history/AstichiV3ParameterHoleSpec.md`
- `dev-docs/history/AstichiV3ParameterHoleImplementationPlan.md`

**Future hole / clause shapes (non-normative):** the current vocabulary covers
block suites, scalar/`*`/`**` expression sites, identifier-shaped demands, and
function parameter-list targets. Composing **additional `except` / `elif` /
`match` `case` clauses**, typed `with` items, decorators, import pieces, and
similar **list-field** AST targets needs a broader shape inventory
(whole-clause supplies, optional `stmt` / `stmt_block`, and finer targets only
where justified). Design space and rationale — including “whole-unit” modeling
vs splitting clause headers and bodies — live in
`dev-docs/history/AstichiV3TargetAdditionalHoleShapes.md` (brainstorm only,
not shipped).

## 5. What is already implemented and working

### 5.1 Core pipeline

The V1 core path exists and is exercised:

- compile
- marker recognition
- permissive hygiene classification
- immutable composable construction
- builder graph creation
- build merge
- materialize
- emit
- provenance encode/decode/verify

### 5.2 External bind (V2 Phase 1)

Shipped behavior:

- `BasicComposable.bind(mapping=None, /, **values)`
- kwargs win over positional mapping on key collision
- keys must be valid identifiers
- unknown keys reject
- rebinding an already-bound external rejects
- values are restricted to:
  - `None`
  - `bool`
  - `int`
  - `float`
  - `str`
  - recursive `tuple`
  - recursive `list`
  - recursive `dict`
- unsupported values reject:
  - `set`
  - `bytes`
  - callables
  - arbitrary objects
  - recursive containers
- bind substitution is scope-aware
- `materialize()` rejects unresolved `bind_external` demands

### 5.3 Materialize and gate behavior

Current materialize behavior that is already in place:

- unresolved `astichi_hole(...)` rejects
- the materialize gate checks each additive hole in its own insert region, so a
  nested fill cannot satisfy a separate mandatory hole of the same name
- unfilled defaulted block holes lower their fallback suite before the
  materialize gate checks selected markers; filled defaulted block holes lower
  to ordinary block-hole anchors and their local insert shells
- unresolved `astichi_bind_external(...)` rejects
- unmatched block-form `@astichi_insert(name)` rejects
- unmatched bare statement `astichi_insert(name, expr)` rejects
- unmatched parameter-form `@astichi_insert(name, kind="params")` rejects
- user-authored `astichi_insert(...)` rejects in default
  `source_kind="authored"` compile mode; `astichi_hole(...)` plus builder
  wiring is the public composition surface, and `astichi_funcargs(...)` is the
  authored call-argument payload surface; parameter holes use
  `name__astichi_param_hole__` plus `def astichi_params(...): pass`
- authored `astichi_funcargs(...)` lowers through generated internal
  `astichi_insert(...)` wrappers before realization
- authored `def astichi_params(...): pass` lowers through generated internal
  `@astichi_insert(..., kind="params")` wrappers and realizes into the target
  function signature before boundary resolution and hygiene
- matched source-level inserts flatten into hole positions
- builder-added contributions become insert shells before materialize, then are
  flattened and hygienically renamed if needed
- the first immediate `.astichi_v` / `._` segment after
  `astichi_ref(...)` or `astichi_pass(name)` is transparent and strips exactly
  once during materialize; any later postfix syntax is real surface on the
  lowered result
- bare statement-form `astichi_ref(...)` / `astichi_pass(...)` rejects at
  compile time; both are value-form surfaces in authored code
- residual `astichi_keep`, `astichi_export`, `astichi_comment`, and current
  `astichi_definitional_name` markers are stripped by executable
  `materialize()`; if stripping empties a non-module Python suite, materialize
  leaves an explicit `pass` so emitted source stays valid Python

### 5.4 Hygiene

Implemented hygiene building blocks:

- permissive vs strict unresolved-name analysis
- keep-name preservation
- two-level trust / inheritance model for cross-scope names
  (soft-pin `preserved_names` vs hard-pin `trust_names`, tracked
  per-Astichi-scope for Store occurrences and module-wide for
  import occurrences; see §11.2 `006` `6c` for the full contract)
- scope identity assignment for fresh Astichi scopes
- rename-on-collision with suffix form:
  - `name__astichi_scoped_<n>`
- expression-form insert wrappers receive fresh Astichi scope treatment
- real `FunctionDef` / `AsyncFunctionDef` bodies are Python function scopes;
  their parameter names are scope bindings that stay stable, while ordinary
  function-local body bindings can still be renamed when inserted snippets
  collide with those parameters

Scope isolation is strict (and intentional):

- every Astichi scope (module root, every root instance under the
  merge-time root wrap, every builder contribution shell, every
  expression-form insert wrapper) owns its own lexical name space
- cross-scope wiring is *explicit*: declare intent via
  `astichi_import` (declaration-form consumer side),
  `astichi_pass` (value-form consumer side),
  `astichi_export` (supplier side, published to the composable
  boundary), `__astichi_arg__` / `__astichi_keep__` suffixes, or the
  builder-level equivalents `arg_names=`, `keep_names=`, and
  `builder.assign.<Src>.<inner>.to().<Dst>.<outer>`
- free-name references inside a shell that are not wired across the
  boundary are local to that shell — full stop
- whatever the user wrote on those names is preserved faithfully;
  astichi does not silently capture an outer binding. If the user
  wrote broken code on a purely-local name (e.g. `total = total + 1`
  in a shell with no `astichi_import(total)` and no prior local
  initialisation), the emitted program faithfully reflects that, and
  running it will raise `NameError` / `UnboundLocalError` at the
  user's own broken statement — astichi's job is lexical fidelity,
  not guessing user intent
- see §9.3 for the historical framing of this rule (formerly tracked
  as "004 Gap 3", now closed as intended behaviour)

## 6. Code map

These are the active ownership points in the codebase.

- `src/astichi/frontend/api.py`
  - public `compile`
  - origin padding
- `src/astichi/ast_provenance.py`
  - AST source-file metadata
  - Astichi-aware source-location copy helper
- `src/astichi/lowering/markers.py`
  - marker recognition
  - marker capability objects
- `src/astichi/lowering/parameters.py`
  - parameter-hole target validation
  - `def astichi_params(...): pass` payload validation and extraction
- `src/astichi/lowering/external_bind.py`
  - Phase 1 bind substitution engine
- `src/astichi/hygiene/api.py`
  - name classification
  - scope identity
  - rename pass
- `src/astichi/model/basic.py`
  - `BasicComposable`
  - `bind`
- `src/astichi/model/ports.py`
  - demand/supply extraction
  - compatibility checks
- `src/astichi/model/external_values.py`
  - bind-value validation and AST conversion
- `src/astichi/builder/graph.py`
  - raw graph structures
- `src/astichi/builder/handles.py`
  - fluent builder DSL; indexed paths; `builder.assign` ref-path chains
- `src/astichi/path_resolution.py`
  - emitted insert-shell metadata parsing
  - descendant ref-path resolution
- `src/astichi/materialize/api.py`
  - `build_merge`
  - materialize gate
  - insert flattening
  - parameter wrapper realization
  - comment-marker stripping / `emit_commented()` rendering
  - hygiene closure
- `src/astichi/emit/api.py`
  - source emission
  - provenance encoding/extraction/verification

Missing Phase 2 files that should be added next:

- `src/astichi/lowering/unroll_domain.py`
- `src/astichi/lowering/unroll.py`
- `tests/test_unroll_domain.py`
- `tests/test_unroll.py`

## 7. Current tests and where to extend them

Existing high-signal tests:

- `tests/test_frontend_compile.py`
  - compile origin padding and syntax-error origin behavior
- `tests/test_lowering_markers.py`
  - marker recognition
- `tests/test_hygiene.py`
  - name classification, scope identity, collision renaming
- `tests/test_model.py`
  - port extraction
- `tests/test_external_values.py`
  - bind value-shape policy
- `tests/test_external_bind.py`
  - scope-aware external substitution
- `tests/test_bind_external.py`
  - public `.bind(...)`
- `tests/test_parameter_holes.py`
  - parameter-hole marker recognition
  - parameter payload recognition and shape rejection
  - duplicate-name/cardinality rejection
  - optional annotation-hole overfill rejection
- `tests/test_build_merge.py`
  - builder merge behavior
- `tests/test_materialize.py`
  - materialize gate and end-to-end semantics
- `tests/test_emit.py`
  - source emission and provenance
- `tests/test_comments.py`
  - comment marker validation, stripping, source-location expansion, and
    `emit_commented()` rendering
- `tests/test_ast_goldens.py` plus `tests/data/gold_src/`
  - canonical successful behavior cases, pre-materialized provenance,
    emitted-source recompile/materialize round trip, and stable generated
    output

Focused test commands:

- full suite:
  - `uv run --with pytest pytest -q`
- Python-version matrix:
  - `uv run python tests/versioned_test_harness.py run-tests-all --pytest-args -q`
- typical focused runs:
  - `uv run --with pytest pytest tests/test_ast_goldens.py -q`
  - `uv run --with pytest pytest tests/test_unroll_domain.py -q`
  - `uv run --with pytest pytest tests/test_unroll.py -q`
  - `uv run --with pytest pytest tests/test_parameter_holes.py -q`
  - `uv run --with pytest pytest tests/test_build_merge.py -q`
  - `uv run --with pytest pytest tests/test_materialize.py -q`

## 8. Locked decisions that new work must respect

These decisions are already made and should be treated as stable.

- Compile origin padding is done by source padding, not AST coordinate rewrites.
- Column offset matters only for single-line snippets.
- Builder target addressing is root-instance-first.
- Indexed target addressing already uses `TargetHandle.__getitem__`.
  - Phase 2 must consume the stored path.
  - Phase 2 must not redesign the handle.
- Equal additive edge order resolves by insertion order.
- `bind()` is snapshot-based and returns a new immutable composable.
- `materialize()` currently returns another `BasicComposable`, not a code object.
- Provenance defaults to `True` on `emit`.
- Provenance is all-or-nothing from the public surface.
- Unroll is an additive V2 feature, not a reason to widen the surface into
  runtime parameter-dict domains or replacement semantics.

## 9. Current incomplete / deferred areas

This section is the active handoff. If it conflicts with historical docs, this
summary wins. Older issue write-ups and archived plans are rationale, not work
queues.

### 9.1 Phase 3 polish remains

Phase 2 unroll, the 005 identifier cluster, 006 cross-scope threading, V3
call-argument payloads, and V3 parameter holes are implemented. Remaining work
is polish and tightening:

- shared scope-boundary helper only where it removes real duplication
- user-facing docs and snippet polish as new surfaces settle
- source-origin diagnostics and error-timing documentation
- `compile_to_code` after emit/materialize behavior is stable
- final V2 exit-gate review

### 9.2 Deferred identifier conveniences

These are known deferrals, not current blockers:

- `wire_identifier(...)` on builder slot handles is not implemented. Use
  `arg_names=`, `.bind_identifier(...)`, target-adder `arg_names=`, or
  `builder.assign.<Src>.<inner>.to().<Dst>.<outer>` instead.
- `ast.Attribute` identifier-slot coverage is deferred until a concrete
  consumer requires it. Do not model attribute components as identifier slots
  speculatively.
- Address aliases remain deferred. Keep raw build/ref paths as the long-lived
  identity unless a real feature needs aliases.

### 9.3 Soundness diagnostics

Strict Astichi scope isolation is implemented and intentional: unwired names in
an inserted shell do not silently capture same-spelled names from another
Astichi scope. They are shell-local and may be renamed apart.

Possible future hardening is diagnostic, not a change to the scope contract:

- a materialize gate for unresolved implied/free names inside shells, if the
  product wants hard errors instead of faithfully emitted code that may raise a
  normal Python `NameError` / `UnboundLocalError` when run
- clearer diagnostics around missing `astichi_import(...)` / `astichi_pass(...)`
  wiring when user intent is likely cross-scope sharing

Self-referential unwired locals such as `total = total + 1` remain a strict
scope-isolation contract, not a bug: without `astichi_import(total)` or explicit
builder wiring, the name is local to that inserted scope.

### 9.4 Historical docs handling

Completed specs and implementation plans may be moved to `dev-docs/history/`
and listed in `dev-docs/history/README.md`. Do not maintain status, links,
or wording inside archived docs unless explicitly asked. The active truth belongs
in this summary, `docs/reference/`, reference snippets, tests, and goldens.

## 10. Delivery discipline

For each real substep:

- change only the owning layer unless the step explicitly spans layers
- add focused tests first or alongside the change
- prefer goldens / canonical fixtures for successful end-to-end behavior
- keep bespoke tests focused on recognition, diagnostics, and expected failures
- run focused tests
- run the full suite before declaring the step complete
- run the Python-version matrix for changes that affect emitted source,
  materialization, syntax, or version-sensitive AST behavior
- update this summary when the project state changes
- if following roll-build discipline, commit and tag by step in the current
  owning checkout/branch; do not use worktrees or parallel rollout branches
  unless the user explicitly asks for them

Soft implementation rule:

- keep each substep small enough that it can be reviewed and reverted
  independently

## 11. If you are taking over the project right now

Do this, in order:

1. Read this file.
2. Read `dev-docs/AstichiCodingRules.md`.
3. Confirm the current suite still passes:
   `uv run --with pytest pytest -q`.
4. For version-sensitive or emitted-source work, run:
   `uv run python tests/versioned_test_harness.py run-tests-all --pytest-args -q`.
5. Use `docs/reference/`, snippets, and goldens for current behavior.
6. Do not use archived docs as active plans. Only consult
   `dev-docs/history/` for original rationale when a concrete question
   requires it.
7. When adding or changing behavior, update this summary, reference docs,
   snippets, and tests/goldens in the same change.

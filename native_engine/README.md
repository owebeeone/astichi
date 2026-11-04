# Astichi Native Engine Skeleton

This directory contains the production native-extension skeleton for the
perf-refactor lower engine.

The extension currently exposes version, capability, self-test, and native
engine-handle lifecycle functions only. It does not route
compile/build/materialization behavior to native code yet, and it must not be
selected as a usable native lower engine until it advertises the full
lower-engine capability set from
`dev-docs/history/perf-refactor/NativeLowerEngineDetailedPlan.md`.

N1 core functions:

- `engine_create(request=None)`
- `engine_close(handle)`
- `engine_snapshot(handle)`
- `engine_assert_same_owner(left, right)`

N2 registry functions:

- `register_surface_bundle(engine, bundle_snapshot)`
- `surface_bundle_snapshot(engine)`

N3 parser/IR functions:

- `parse_module(source, filename=None, location_policy="native")`
- `compile_composable(source, filename=None)`
- `copy_to_python_ast(native_module, location_policy="native")`
- `to_source(native_module, location_policy="native")`
- `bench_parse_convert(source, iterations, filename=None, location_policy="native")`
- `parser_backend()`

N4a template extraction functions:

- `extract_template_snapshot(engine, source, filename=None, line_number=1)`

N4b extends `extract_template_snapshot(...)` to direct call markers for
expression/block holes, external/ref bindings, identifier import/pass/export,
keep, pyimport, and comments.

N4c extends `extract_template_snapshot(...)` to identifier suffix markers for
names, definition spellings, function parameters, call keywords, and imports.

N4d extends `extract_template_snapshot(...)` to payload production records for
expression/block payloads, `astichi_params`, and `astichi_funcargs`.

N4e extends `extract_template_snapshot(...)` to expression-form
`astichi_insert(...)`, decorator-form insert metadata validation, and
decorator-carried records when the insert target has a matching hole.

Build explicitly from the Astichi repo root:

The native dependencies require Rust 1.85 or newer. The private crate uses
PyO3 0.29.3, SHA-2 0.11, and RustPython parser/AST 0.4.0; dependency versions are
locked in `native_engine/Cargo.lock`.

```bash
uv run python native_engine/build.py
```

Release wheels and sdists built with `python -m build` compile the extension
via the Hatch `hatch_build.py` hook (see `pyproject.toml`). PyPI publishes
platform wheels for Linux, macOS, and Windows; because the crate uses the
stable ABI, one `cp312-abi3` wheel per platform covers CPython 3.12 and later.
`pip install` from sdist tries to compile when no matching wheel exists.

`build.py` copies the compiled library to the interpreter's version-specific
name for local development, plus a stable-ABI name: `*.abi3.so` on Linux and
macOS, and a plain `_astichi_native_engine.pyd` on Windows, which has no abi3
suffix. Wheels bundle only the stable-ABI copy. Set `ASTICHI_SKIP_NATIVE_BUILD=1`
for a Python-only install without Rust.

The build copies an ignored extension artifact into `native_engine/` so
`astichi.lower_engine.native` can discover it during local development.

Run the focused skeleton tests:

```bash
uv run --with pytest pytest tests/test_native_engine_skeleton.py -q
```

Default Astichi imports and tests must pass without building this extension.
Selection falls back to Python before work starts when the extension is absent
or present but not lower-engine capable.

Use the Python build and focused Python tests as the verification gate. Direct
`cargo test` is not a useful gate for this PyO3 extension skeleton because the
test harness tries to execute the extension crate outside the Python loader.

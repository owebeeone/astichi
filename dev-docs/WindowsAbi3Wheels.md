# Windows abi3 wheels

Status: implemented locally, uncommitted, unreleased. Verified on Windows only;
CI and the Linux/macOS release builds have not run this change.

## Problem

Astichi 1.1.3 publishes one `cp312-abi3` wheel each for Linux and macOS, but
three Windows wheels (`cp312-cp312`, `cp313-cp313`, `cp314-cp314`). Windows
CPython 3.15 therefore has no binary wheel and falls back to a Rust source build.

The extension was already stable-ABI on Windows. `native_engine/Cargo.toml`
enables PyO3's `abi3-py38` feature, and the 1.1.3 Windows module imports only
`python3.dll`. Only its name and wheel tag were version-specific:

- `native_engine/build.py` copies the library to the `EXT_SUFFIX` name
  (`.cp313-win_amd64.pyd`) and adds a stable-ABI copy only when
  `importlib.machinery.EXTENSION_SUFFIXES` contains an `abi3` suffix. Windows
  has none, because a Windows stable-ABI module is a plain `.pyd`.
- `hatch_build.py` detected abi3 from `abi3` in a filename, so Windows wheels
  received the interpreter's own ABI tag.

## Change

- `native_engine/build.py` also writes `_astichi_native_engine.pyd` on Windows.
- `hatch_build.py` decides abi3 from the PyO3 `abi3*` feature in
  `native_engine/Cargo.toml`. When it is set, the hook bundles only the
  stable-ABI artifact (plain `.pyd` on Windows, `*.abi3.so` elsewhere) and
  tags the wheel `cp3N-abi3-<platform>`. Without the feature it keeps the
  previous version-tagged behavior.
- Linux/macOS output is unchanged: the same `*.abi3.so` artifact and tag.
- `pyproject.toml` needs no cibuildwheel change. Its `build` selector already
  lists cp312–cp314 for every platform, and Linux/macOS already publish a single
  abi3 wheel, showing that cibuildwheel reuses and tests an abi3 wheel on the
  later interpreters. Only its comment was updated.
- `tests/test_native_wheel_tag.py` covers artifact selection and the fallback.

## Evidence (Windows 11, 2026-11-04)

- `ASTICHI_REQUIRE_NATIVE_BUILD=1 uv build --wheel -p 3.12` produced
  `astichi-1.1.3-cp312-abi3-win_amd64.whl`. `WHEEL` records
  `Tag: cp312-abi3-win_amd64`; the only extension file is the root-level
  `_astichi_native_engine.pyd`, which imports `python3.dll` and no
  version-specific Python DLL. A rebuild from the final hook gives the same tag
  and contents.
- That single wheel installed into fresh CPython 3.12.14, 3.13.5, 3.14.7 and
  3.15.0rc2 environments, and later into CPython 3.15.2. Each loaded the native extension from
  `site-packages`, selected `native-rust`, and executed a minimal composition.
- The full suite, run against each installed wheel with `src` off the import
  path and both lower engines in the matrix:

  | CPython | Passed | Failed | Skipped |
  | --- | --- | --- | --- |
  | 3.12.14 | 2556 | 2 | 104 |
  | 3.13.5 | 2556 | 2 | 104 |
  | 3.14.7 | 2646 | 2 | 15 |
  | 3.15.0rc2 | 2548 | 10 | 105 |
  | 3.15.2 | 2548 | 10 | 105 |

  All failures also occur on unmodified `main` run from source, so they are
  not caused by this change:
  - `test_build_run_tests_invocation_preserves_pytest_args` (both engines,
    every version) compares a Windows `tests\...` path with the expected
    `tests/...`, a Windows-only test issue.
  - Four `test_ast_goldens.py` fixtures (both engines, 3.15 only:
    `defaulted_hole_bindings`, `import_arg_identifier`,
    `pyimport_with_docstring_and_future`, `ref_param_hygiene`) raise the
    provenance round-trip mismatch in emit, including on the pure-Python
    engine. They fail identically on 3.15.0rc2 and the final 3.15.2, so this is
    an existing Astichi 3.15 issue, not packaging. Whether it also occurs on
    Linux/macOS 3.15 has not been checked.
- The new hook tests pass (4 tests × 2 engine variants).
- yidl-dataclass (its `transient-field` branch, pinned to Astichi 1.1.3) passes
  its full suite on CPython 3.15.2 with this wheel installed: 318 passed and
  1 skipped with each lower engine.

## Not verified

- cibuildwheel on GitHub Actions for Windows: whether it emits exactly one
  Windows wheel and tests it on cp313/cp314. Run the publish workflow's build
  job (for example on a branch) before release.
- Linux/macOS builds after this change; the code path there is unchanged.
- No release, tag or upload was made.

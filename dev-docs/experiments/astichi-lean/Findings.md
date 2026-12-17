# Findings outside the guard experiment

Observed at Astichi 16aca47 with the local native extension and CPython 3.14.3.
No production changes were made.

* **Descriptor differences.** The [fallback discrepancy](../../proposals/AstichiLeanFindings.md)
  reproduced with the matrix disabled. Both outputs return True. The Shapes
  fixture also lists print as a scalar demand under Python only. Capture
  source and explicit insertion events until the two descriptor paths can
  be compared in isolation. Neither difference blocks these fixtures.
* **Boundary validation.** A forwarding fragment containing both
  `astichi_import(state)` and `astichi_export(state)` followed by a block
  hole failed validation under Python but was accepted in the local native
  probe. Import alone worked under both. Check build parity and expected
  validation before diagnosing an engine defect.
* **Native assembly hygiene.** The four descriptor, parameter, merge and
  assembler-scope test modules produced 201 passes and seven failures.
  Running the scope module alone reproduced 57 passes and seven failures.
  Five collision variants, native rename and kept-name collision reported
  no native composable at scope.build. Reproduce from the member root with
  `uv run --offline --no-sync --with pytest python -B -m pytest -p no:cacheprovider -q tests/test_assembler_scope.py`.
  Check native build freshness and materialisation coverage separately.
  This limits general claims about hygiene. It does not block the admitted
  shapes, which compare resolved syntax before applying any theorem.

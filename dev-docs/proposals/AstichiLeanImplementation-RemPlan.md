# Astichi Lean implementation review · Remediation 1

Both [Code](AstichiLeanImplementation-ReviewCode.md) and
[State](AstichiLeanImplementation-ReviewState.md) returned NO-GO on
`992147b237bf512884ed47115aa07e1e610a9a9e`. Six reports of four local
problems. All are accepted. Work stays inside the requested experiment and
its review documents. No new prerequisites or production changes.

| Findings | Responsible component and disposition | Closure test |
|---|---|---|
| Code P0-1, State P2-2 | Use the higher severity. Withhold execution when a literal or bound function name captures the exception constructor. Check the flat translation too. | Exercise both spellings and both insertion orders on both engines. Compare the real exception with an ordinary control. |
| Code P2-1, State P2-1 | Track fallback ancestry per external index use. Discharge only when every use is discarded. | Verify absent, replaced and shared live key cases. Lean must check independence of the dead key. |
| Code P2-2 | Keep owner equality as a premise at intermediate stages with an unbound root key. Require real equality at bound stages. | Replay Lean for both authoring orders and retain the wrong-owner negative control. |
| State P2-3 | Bind the run to pre-verification input identities and refuse publication on drift. | Mutate an input after simulated replay and verify no successful report is published. Check a stable run too. |

The design and original requirements remain unchanged. The two original
reviewers must retrace their own cases before acceptance.

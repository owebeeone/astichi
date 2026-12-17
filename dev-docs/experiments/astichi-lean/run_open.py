"""Check generated fragment definitions, staged applications and independent observations."""

from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path
import re
import sys
import subprocess
import tempfile

from lifecycle import declaration, execute, gold, method, owner


def observations(outputs: dict[str, str]) -> dict:
    """Run only trusted fixtures, in the Lifecycle checkout's own environment."""
    assert owner() == "audit"
    info = dict(owner=owner(), python=sys.version, cases={})
    for label, output in outputs.items():
        node = ast.parse(output).body[-1]
        tree = ast.parse(gold.read_text())
        target = method(tree)
        if label == "DefaultCase":
            assert ast.dump(node) == ast.dump(target)
        ast.increment_lineno(node, target.lineno - node.lineno)
        target.body = node.body
        assert ast.dump(node) == ast.dump(target)
        samples = [
            execute(tree, target, False, active, v)
            for active, v in [(None, 2), (0, 0), (0, 2), (1, 0), (1, 2)]
        ]
        assert all(
            row["expected_group"] == 1 and row["mapping"] == [0, 1] for row in samples
        )
        info["cases"][label] = samples
    return info


def trace_claim(i: int, row: dict) -> str:
    from check import nat

    active = "false" if row["active"] is None else "_g == " + nat(row["active"])
    working = "none" if row["working"] is None else "some " + nat(row["working"])
    events = []
    for event, *values in row["events"]:
        assert event in ("lookup", "entered", "write")
        events.append(" ".join(["." + event, *map(nat, values)]))
    error = str(row["error"] is not None).lower()
    return f"""
theorem trace{i} :
    observe 0 (execute model_complete ⟨id,fun _g => {active}⟩ 0 {nat(row['value'])} initial) =
      ({error}, ⟨{nat(row['current'])}, {working}⟩, [{', '.join(events)}]) := by decide
"""


def render(cases: dict, runs: dict) -> tuple[str, list[str]]:
    lines = ["import Before", "open Open"]
    names = []
    for name, data in cases.items():
        lines.append(f"namespace {name}")
        code = data["lean"]
        for i, row in enumerate(runs["cases"].get(name, [])):
            code += trace_claim(i, row)
        lines.extend([code, "end " + name])
        names.extend(name + "." + n for n in re.findall(r"^theorem (\w+)", code, re.M))
    lines.extend("#print axioms " + n for n in names)
    return "\n".join(lines) + "\n", names


def challenge() -> None:
    """Try to apply the real theorem to an unrelated owner. A parser error is no witness."""
    with tempfile.TemporaryDirectory() as tmp:
        file = Path(tmp) / "Challenge.lean"
        file.write_text("""import Before
open Open
example (h : Option Block) (active : Nat → Bool) :
    Protects (PropertyRule.model_stage0 0 h) ⟨id, active⟩ 1 := by
  apply PropertyRule.openGuard
  rfl
""")
        run = subprocess.run(
            ["lake", "env", "lean", file], capture_output=True, text=True
        )
        diagnostic = run.stdout + run.stderr
        if run.returncode == 0 or "rfl" not in diagnostic or "error:" not in diagnostic:
            raise AssertionError(
                "wrong-owner proof did not fail at its wiring premise: " + diagnostic
            )


def fingerprints(inputs: list[Path]) -> dict[str, str]:
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}


def publish(result: Path, report: dict, inputs: list[Path]) -> None:
    encoded = json.dumps(report, indent=2) + "\n"
    after = fingerprints(inputs)
    changed = [
        name for name, value in report["sha256"].items() if after.get(name) != value
    ]
    if changed:
        raise RuntimeError(f"verification inputs changed: {changed}")
    result.write_text(encoded)


def main():
    from check import audit, command, lifecycle, sources

    if not __debug__:
        raise RuntimeError("Assertions required")
    result = Path("open-results.json")
    target = Path("Composed.lean")
    result.unlink(missing_ok=True)
    target.unlink(missing_ok=True)
    inputs = [
        sources,
        declaration,
        gold,
        *map(
            Path,
            (
                "lean-toolchain",
                "lakefile.toml",
                "Open.lean",
                "Model.lean",
                "Contracts.lean",
                "lifecycle.py",
                "check.py",
                "observe.py",
                "open_cases.py",
                "open_fragments.py",
                "open_contract.py",
                "test_open.py",
                "translate.py",
                "run_open.py",
            ),
        ),
    ]
    checked = fingerprints(inputs)
    runtime = lifecycle / ".venv/bin/python"
    build = command("lake", "build", "Open")
    laws = re.findall(r"^theorem (\w+)", Path("Open.lean").read_text(), re.M)
    audit(build, ["Open." + name for name in laws])
    command("lake", "env", "leanchecker", "-v", "Open")
    report = dict(
        lean=command("lean", "--version").strip(),
        python=sys.version,
        laws=laws,
        sha256=checked,
        engines={},
    )
    for repo in (Path("../../.."), lifecycle):
        report[repo.resolve().name] = command(
            "git", "-C", repo, "rev-parse", "HEAD"
        ).strip()
    for engine in ("python", "native"):
        env = dict(
            ASTICHI_LOWER_ENGINE=engine,
            ASTICHI_LOWER_ENGINE_MATRIX="0",
            PYTHONOPTIMIZE="",
        )
        # Build the reusable proof in isolation, with no examples or output available.
        before = Path("Before.lean")
        before.write_text(
            command(sys.executable, "-B", "open_cases.py", "before", **env)
        )
        log = command(
            "lake", "env", "lean", "-o", ".lake/build/lib/lean/Before.olean", before
        )
        open_audit = [line for line in log.splitlines() if "axioms" in line]
        audit(
            log,
            [
                ns + "." + t
                for ns in ("PropertyRule", "SimpleRule")
                for t in ("openGuard", "activeGuard")
            ],
        )
        command("lake", "env", "leanchecker", "-v", "Before")
        challenge()
        print(engine, "open proofs replayed before insertion", flush=True)
        command(sys.executable, "-B", "test_open.py", **env)
        owner_index = (None, "audit").index(owner())
        cases = json.loads(
            command(sys.executable, "-B", "open_cases.py", str(owner_index), **env)
        )
        outputs = {
            name: case["output"]
            for name, case in cases.items()
            if case["output"] and "@audit.setter" in case["output"]
        }
        assert set(outputs) == {
            "DefaultCase",
            "Inspected",
            "Prebound",
            "NestedCase",
            "NoComparison",
            "Stop",
            "Throw",
            "WrongFirst",
            "WrongBoth",
        }
        runs = json.loads(
            command(
                runtime,
                "-B",
                "run_open.py",
                "observe",
                data=json.dumps(outputs),
                PYTHONOPTIMIZE="",
            )
        )
        code, names = render(cases, runs)
        for name, case in cases.items():
            if name in outputs or name in (
                "Simple",
                "LateBinding",
                "Absent",
                "Present",
                "Ordered",
                "Discarded",
                "ErasedKey",
            ):
                assert name + ".materialized" in names
            if name in (
                "Simple",
                "LateBinding",
                "DefaultCase",
                "Inspected",
                "Prebound",
                "NestedCase",
                "NoComparison",
                "Stop",
                "Throw",
            ):
                assert name + ".completeGuard" in names
                for n in range(1, len(case["history"])):
                    assert f"{name}.stage{n}" in names
            if name in ("WrongFirst", "WrongBoth"):
                assert name + ".unsafeBinding" in names
        target.write_text(code)
        log = command(
            "lake", "env", "lean", "-o", ".lake/build/lib/lean/Composed.olean", target
        )
        audit(log, names)
        command("lake", "env", "leanchecker", "-v", "Composed")
        obligations = {}
        for name, case in cases.items():
            outcomes = {}
            for n in names:
                if n.startswith(name + "."):
                    outcomes[n] = "proven"
                    if n.endswith(".unsafeBinding"):
                        outcomes["inactive rejection for the declared owner"] = (
                            "disproven"
                        )
                    if n.endswith(".notAlways"):
                        outcomes["all completions raise"] = "disproven"
            if "unsupported" in case["history"][-1]:
                outcomes["assembly execution"] = "unsupported"
            outcomes["universal Python correspondence"] = "unsupported"
            obligations[name] = outcomes
        report["engines"][engine] = dict(
            open_audit=open_audit,
            wrong_owner_proof_refused=True,
            cases=cases,
            observations=runs,
            claims=obligations,
            axioms=[line for line in log.splitlines() if "axioms" in line],
            before=hashlib.sha256(before.read_bytes()).hexdigest(),
            generated=hashlib.sha256(code.encode()).hexdigest(),
        )
        print(
            engine,
            len(names),
            "generated theorems,",
            sum(len(x) for x in runs["cases"].values()),
            "Python comparisons",
        )
    assert (
        report["engines"]["python"]["observations"]
        == report["engines"]["native"]["observations"]
    )
    assert (
        report["engines"]["python"]["before"] == report["engines"]["native"]["before"]
    )
    report["remaining"] = {
        "all YIDL selections preserve ownership": "unsupported",
        "collection conversion and rollback": "unsupported",
        "arbitrary Python effects": "unsupported",
    }
    publish(result, report, inputs)


if __name__ == "__main__":
    if sys.argv[1:] == ["observe"]:
        print(json.dumps(observations(json.load(sys.stdin))))
    else:
        main()

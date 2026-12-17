"""Run from this directory with the Astichi environment and Lean on PATH."""

import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

from lifecycle import declaration, gold
from observe import lifecycle, sources


def command(*args, data=None, **env):
    proc = subprocess.run(
        args, text=True, input=data, stdout=subprocess.PIPE, env={**os.environ, **env}
    )
    if proc.returncode:
        print(proc.stdout, file=sys.stderr)
        proc.check_returncode()
    return proc.stdout


def nat(value):
    if type(value) is not int or value < 0:
        raise ValueError(value)
    return str(value)


def evidence(row, number):
    a, b = map(nat, row["keys"])
    x, y = map(nat, row["mapping"])
    activity = "false" if row["active"] is None else "_g == " + nat(row["active"])
    working = "none" if row["working"] is None else "some " + nat(row["working"])
    events = []
    for name, *args in row["events"]:
        assert name in ("lookup", "entered", "write")
        events.append(" ".join(["." + name, *map(nat, args)]))
    error = str(row["error"] is not None).lower()
    return f"""
theorem trace{number} :
    let c : Context := ⟨fun i => if i = 0 then {x} else {y}, fun _g => {activity}⟩
    observe 0 (setter c {a} {b} 0 {nat(row['value'])} initial) =
      ({error}, ⟨{nat(row['current'])}, {working}⟩, [{', '.join(events)}]) := by decide
#print axioms trace{number}
"""


def audit(log, names):
    for name in names:
        match = re.search(
            rf"'{name}' (?:does not depend on any axioms|depends on axioms: \[([^\]]*)\])",
            log,
        )
        if not match:
            raise ValueError("No audit for " + name)
        used = set(match[1].split(", ")) if match[1] else set()
        if used - {"Classical.choice", "Quot.sound", "propext"}:
            raise ValueError((name, used))


def main():
    if not __debug__:
        raise RuntimeError("Run with Python assertions enabled")
    os.environ.pop("PYTHONOPTIMIZE", None)
    result = Path("results.json")
    result.unlink(missing_ok=True)
    Path("Evidence.lean").unlink(missing_ok=True)
    report = dict(lean=command("lean", "--version").strip(), engines={})
    for project in (Path("../../.."), lifecycle):
        report[project.resolve().name] = command(
            "git", "-C", project, "rev-parse", "HEAD"
        ).strip()
    lines = ["import Contracts\n"]
    count = 0
    for engine in ("python", "native"):
        payload = command(
            sys.executable,
            "-B",
            "observe.py",
            ASTICHI_LOWER_ENGINE=engine,
            ASTICHI_LOWER_ENGINE_MATRIX="0",
        )
        observed = json.loads(payload)
        actual = json.loads(
            command(lifecycle / ".venv/bin/python", "-B", "lifecycle.py", data=payload)
        )
        report["engines"][engine] = dict(assembly=observed, execution=actual)
        base = actual["rows"][0]
        owner = nat(base["expected_group"])
        first, second = map(nat, base["keys"])
        x, y = map(nat, base["mapping"])
        lines.append(f"""
theorem output{engine} (s : State) (v : Nat) (active : Nat → Bool)
    (off : active {owner} = false) :
    let c : Context := ⟨fun i => if i = 0 then {x} else {y}, active⟩
    c.key {second} = {owner} ∧ rejected 0 s (setter c {first} {second} 0 v s) := by
  intro c
  exact ⟨rfl, inactive c (fun _ => {owner}) 0 {first} rfl off s (updateStep c {second} 0 v)⟩
#print axioms output{engine}
""")
        guard = observed["guard"]
        group = nat(guard["group"])
        writes = ", ".join(".write 0 " + nat(n) for n in guard["writes"])
        lines.append(f"""
theorem nested{engine} (s : State) (c : Context) (wiring : c.key {group} = 1)
    (off : c.active 1 = false) :
    rejected 0 s (guardTx c {group} (run [{writes}]) s) :=
  inactive c (fun _ => 1) 0 {group} wiring off s _
#print axioms nested{engine}
""")
        for row in actual["rows"]:
            lines.append(evidence(row, count))
            count += 1
        print(
            engine,
            "fallback metadata",
            observed["observations"]["default_flag"],
            "trace cases",
            len(actual["rows"]),
            flush=True,
        )
    target = Path("Evidence.lean")
    target.write_text("".join(lines))
    files = [
        gold,
        declaration,
        sources,
        target,
        *map(
            Path,
            (
                "Contracts.lean",
                "Model.lean",
                "observe.py",
                "lifecycle.py",
                "check.py",
                "lakefile.toml",
                "lean-toolchain",
            ),
        ),
    ]
    report["sha256"] = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files
    }
    start = time.monotonic()
    build = command("lake", "build")
    names = re.findall(r"^theorem (\w+)", Path("Contracts.lean").read_text(), re.M)
    audit(
        build,
        names
        + ["nestedpython", "nestednative", "outputpython", "outputnative"]
        + [f"trace{i}" for i in range(count)],
    )
    report["build_seconds"] = time.monotonic() - start
    for module in ("Model", "Contracts", "Evidence"):
        command("lake", "env", "leanchecker", "-v", module)
    report["audited"] = (
        names
        + ["nestedpython", "nestednative", "outputpython", "outputnative"]
        + [f"trace{i}" for i in range(count)]
    )
    report["axioms"] = [line for line in build.splitlines() if "axioms" in line]
    assert count == 18
    result.write_text(json.dumps(report, indent=2) + "\n")
    print(
        "Replayed all modules.",
        len(names),
        "contract theorems, 2 nested proofs, 2 setter proofs and",
        count,
        "traces.",
    )


if __name__ == "__main__":
    main()

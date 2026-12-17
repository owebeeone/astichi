"""Run check.py first. Keep the three checks independent of expected outcomes."""

import json
from pathlib import Path
import sys

from check import audit, command, lifecycle, nat


def main():
    if not __debug__:
        raise RuntimeError("Assertions required")
    output = Path("reuse-results.json")
    output.unlink(missing_ok=True)
    source = Path("ReuseEvidence.lean")
    source.unlink(missing_ok=True)
    results = {}
    statements = ["import Reuse"]
    names = []
    for engine in ("python", "native"):
        payload = command(
            sys.executable,
            "-B",
            "reuse.py",
            ASTICHI_LOWER_ENGINE=engine,
            ASTICHI_LOWER_ENGINE_MATRIX="0",
            PYTHONOPTIMIZE="",
        )
        rows = json.loads(
            command(
                lifecycle / ".venv/bin/python",
                "-B",
                "compare.py",
                data=payload,
                PYTHONOPTIMIZE="",
            )
        )
        results[engine] = dict(setters=json.loads(payload), rows=rows)
        for label, row in rows.items():
            sample = row["samples"][0]
            assert sample["mapping"] == [0, 1] and sample["expected_group"] == 1
            if row["key"] is None:
                continue
            name = f"case{engine}{label}"
            names.append(name)
            # Select the claim from the fixture expectation, independently of the key.
            claim = "¬ " if label == "wrong" else ""
            proof = "wrongOwner" if label == "wrong" else "protectOwner"
            statements.extend(
                [
                    f"theorem {name} : {claim}protectedPrefix {nat(row['key'])} := {proof}",
                    f"#print axioms {name}",
                ]
            )
        assert {n for n, r in rows.items() if r["exact"]} == {"default", "wrong"}
        assert {n for n, r in rows.items() if r["wired"]} == {
            "default",
            "pass",
            "early",
            "constant",
            "nested",
            "failure",
        }
        assert {n for n, r in rows.items() if not r["inactive"]} == {"suspend", "wrong"}
        assert {n for n, r in rows.items() if not r["authorized"]} == {
            "early",
            "failure",
            "suspend",
            "wrong",
        }
        assert rows["rare"]["samples"][-1]["working"] == 37
        assert rows["rare"]["inactive"] and not rows["rare"]["extra"]
    assert results["python"] == results["native"]
    source.write_text("\n".join(statements) + "\n")
    audit(
        command("lake", "build", "Reuse"), ["protectOwner", "wrongOwner", "rareFailure"]
    )
    audit(
        command(
            "lake",
            "env",
            "lean",
            "-o",
            ".lake/build/lib/lean/ReuseEvidence.olean",
            source,
        ),
        names,
    )
    for module in ("Reuse", "ReuseEvidence"):
        command("lake", "env", "leanchecker", "-v", module)
    output.write_text(json.dumps(results, indent=2) + "\n")
    print(
        len(names), "model instances replayed. Both engines agree on all nine setters."
    )


if __name__ == "__main__":
    main()

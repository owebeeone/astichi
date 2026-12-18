"""Record-order translation is independent of a particular consumer's schema."""

import unittest
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import astichi
from open_fragments import Fragment


class RecordTests(unittest.TestCase):
    def test_record_plan_orders_equal_keys_stably(self):
        piece = astichi.compile(
            "people = sorted(ctx.records(Users), key=lambda person: person.rank)"
        )
        f = Fragment.inspect("People", piece)
        self.assertIsNotNone(f.records)
        self.assertIn(f.records.lean(), f.lean())
        self.assertFalse(f.records.remaining)
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "Records.lean"
            path.write_text("import Std\n" + f.records.lean() + r"""
open People
def row (rank id : Nat) : Row := fun attr => if attr = "rank" then rank else id
def rows (src : String) := if src = "Users" then [row 1 7,row 0 4,row 1 3] else []
#guard (inputs rows "people").map (fun r => r "id") == [4,7,3]
example : inputs rows "missing" = [] := by rfl
""")
            result = subprocess.run(
                ["lean", "-DwarningAsError=true", path.name],
                cwd=tmp,
                text=True,
                capture_output=True,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_unknown_remainder_is_preserved(self):
        f = Fragment.compile(
            "Mixed",
            "people = sorted(ctx.records(Users), key=lambda x: x.rank)\nnotify()",
        )
        self.assertTrue(f.records.remaining)
        self.assertTrue(f.issues)
        self.assertIn("unknown source_Mixed", f.lean())

    def test_reject_alternate_sort_or_binding(self):
        for key in (
            "lambda x: y.rank",
            "lambda x: x.rank()",
            "lambda x: x.rank, reverse=True",
            "lambda x, y=side_effect(): x.rank",
        ):
            f = Fragment.compile(
                "Mixed", f"people = sorted(ctx.records(Users), key={key})"
            )
            self.assertIsNone(f.records)
            self.assertTrue(f.issues)

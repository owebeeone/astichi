import unittest
import astichi

from open_fragments import Fragment, Assembly, Unsupported


class OpenTests(unittest.TestCase):
    def test_fallback_and_order(self):
        src = """with astichi_hole(body) as astichi_fallback:
    astichi_hole(discarded)
"""
        a = Assembly(Fragment.compile("Root", src))
        self.assertIn("discarded", a.open_term())
        a.add("Root", "body", Fragment.compile("Last", "return"), 1)
        a.add("Root", "body", Fragment.compile("First", "pass"), 0)
        self.assertNotIn("discarded", a.open_term())
        self.assertLess(a.open_term().index("First"), a.open_term().index("Last"))
        self.assertEqual(a.close(), "pass\nreturn")

    def test_unknown(self):
        for source in [
            "yield 1",
            "state = self",
            "print()",
            "try:\n pass\nfinally:\n pass",
        ]:
            p = Fragment.compile("Piece", source)
            self.assertTrue(p.issues)
            self.assertIn(source, p.source)
            with self.assertRaises(Unsupported):
                Assembly(p).open_term()

    def test_external_piece(self):
        p = Fragment.inspect("External", astichi.compile("astichi_hole(body)"))
        self.assertIn("body", p.source)
        self.assertTrue(p.notes)
        self.assertIn("hole_body : Block", p.lean())

    def test_existing_property_and_slot_identity(self):
        from open_cases import property_case, property_source

        a = property_case(property_source())
        for piece in (a.parts["Property"].piece, a.bound("Property")):
            observed = Fragment.inspect("Imported", piece)
            self.assertFalse(observed.issues)
            self.assertIn("hole_compare_guard", observed.lean())
        wrong = (
            a.bound("Property")
            .emit(provenance=False)
            .replace("_y_audit_working", "_y_elsewhere")
        )
        self.assertTrue(Fragment.compile("Other", wrong).issues)

    def test_nested(self):
        a = Assembly(Fragment.compile("Root", "astichi_hole(body)"))
        a.add("Root", "body", Fragment.compile("More", "astichi_hole(inner)"), 0)
        self.assertIn("inner", a.open_term())
        a.add("More", "inner", Fragment.compile("Done", "pass"), 0)
        self.assertEqual(a.close(), "pass")

    def test_still_required_after_inserting_an_open_fragment(self):
        a = Assembly(
            Fragment.compile(
                "Root", "with astichi_hole(body) as astichi_fallback:\n pass"
            )
        )
        a.add("Root", "body", Fragment.compile("Open", "astichi_hole(inner)"))
        with self.assertRaisesRegex(ValueError, "Open.inner"):
            a.application(closing=True)

    def test_unknown_reachable_child_has_path(self):
        a = Assembly(Fragment.compile("Root", "astichi_hole(body)"))
        a.add("Root", "body", Fragment.compile("More", "astichi_hole(inner)"))
        a.add("More", "inner", Fragment.compile("Generator", "if False:\n yield 1"))
        with self.assertRaisesRegex(
            Unsupported, r"Root.body.*More.inner.*Generator.*line 2"
        ):
            a.open_term()
        self.assertIn("unknown tree2", a.lean())

    def test_cycle_does_not_corrupt_history(self):
        root = Fragment.compile("Root", "astichi_hole(body)")
        a = Assembly(root)
        a.add("Root", "body", Fragment.compile("More", "astichi_hole(inner)"))
        original = a.lean()
        with self.assertRaisesRegex(ValueError, "cyclic"):
            a.add("More", "inner", root)
        self.assertEqual(a.lean(), original)

    def test_wrong_slot_is_retained_but_cannot_justify_guard(self):
        from open_cases import property_source

        a = Assembly(Fragment.compile("Setter", property_source()))
        a.bind("Setter", values={"working_slot": "_y_other_working"})
        self.assertIn("_y_other_working", a.tree())
        with self.assertRaisesRegex(Unsupported, "Setter.working_slot"):
            a.open_term()

    def test_import_requires_export(self):
        a = Assembly(Fragment.compile("Root", "def apply(state):\n astichi_hole(body)"))
        a.add(
            "Root",
            "body",
            Fragment.compile(
                "Child", "astichi_import(state)\nstate._y_audit_working = 1"
            ),
        )
        with self.assertRaisesRegex(Unsupported, "missing state export"):
            a.open_term()

    def test_reused_child_has_distinct_occurrences(self):
        a = Assembly(Fragment.compile("Root", "astichi_hole(body)"))
        child = Fragment.compile("More", "astichi_hole(inner)")
        a.add("Root", "body", child)
        a.add("Root", "body", child)
        params = a.application()
        self.assertEqual(len(set(params.paths.values())), 2)
        self.assertEqual(len(params.parameters), 2)

    def test_unresolved_key(self):
        from open_cases import guard_source

        a = Assembly(Fragment.compile("Guard", guard_source))
        self.assertIn("Nat", a.application().parameters.values())
        with self.assertRaisesRegex(ValueError, "Guard.group"):
            a.application(closing=True)

    def test_escaped_lean_source(self):
        from open_fragments import quote

        self.assertEqual(quote('a"\nb'), r'"a\"\x0ab"')

    def test_exception_identity(self):
        from translate import Translation

        for fn, target in [
            ("RuntimeError", None),
            ("RuntimeError__astichi_keep__", None),
            ("name__astichi_arg__", "RuntimeError__astichi_keep__"),
            ("name__astichi_arg__", "Runtime\N{FULLWIDTH LATIN CAPITAL LETTER E}rror"),
            ("name__astichi_arg__", "\N{FULLWIDTH LATIN CAPITAL LETTER R}untimeError"),
            ("name__astichi_arg__", "RuntimeError"),
            ("name__astichi_arg__", "ordinary"),
            ("ordinary", None),
        ]:
            for bind_first in (True, False):
                with self.subTest(fn=fn, target=target, bind_first=bind_first):
                    a = Assembly(
                        Fragment.compile("Root", f"def {fn}(state): astichi_hole(body)")
                    )
                    if target and bind_first:
                        a.bind("Root", names={"name": target})
                    a.add(
                        "Root",
                        "body",
                        Fragment.compile("Throw", "raise RuntimeError()"),
                    )
                    if target and not bind_first:
                        a.bind("Root", names={"name": target})
                    src = a.close()
                    scope = {}
                    exec(src, scope)
                    captured = (target or fn) != "ordinary"
                    name = "RuntimeError" if captured else "ordinary"
                    with self.assertRaises(TypeError if captured else RuntimeError):
                        scope[name](None)
                    self.assertEqual(bool(Translation(src).issues), captured)
                    if captured:
                        self.assertIn("unsupported", a.history[-1])
                        self.assertNotIn("parameters", a.history[-1])
                        with self.assertRaisesRegex(Unsupported, "RuntimeError"):
                            a.application(closing=True)
                    else:
                        self.assertEqual(a.application(closing=True).parameters, {})

    def test_fallback_key_liveness(self):
        call = "state._y_require_active_transaction(astichi_bind_external(group))"
        source = (
            f"def f(state):\n with astichi_hole(body) as astichi_fallback:\n  {call}\n"
        )
        for suffix in ("", f" {call}\n"):
            a = Assembly(Fragment.compile("Root", source + suffix))
            with self.assertRaisesRegex(ValueError, "group"):
                a.application(closing=True)
            a.add("Root", "body", Fragment.compile("Empty", "pass"))
            if suffix:
                with self.assertRaisesRegex(ValueError, "group"):
                    a.application(closing=True)
                a.bind("Root", values={"group": 1})
                self.assertIn("_y_require_active_transaction(1)", a.close())
            else:
                self.assertNotIn("index_root_group", a.open_term())
                self.assertTrue(a.close().endswith("pass"))
            self.assertFalse(a.application(closing=True).parameters)

    def test_wiring_until_bound(self):
        from open_cases import guard_source, simple_contract

        a = Assembly(Fragment.compile("Guard", guard_source))
        a.add("Guard", "body", Fragment.compile("Empty", "pass"))
        a.bind("Guard", values={"group": 1})
        proof = simple_contract.apply(a, "SimpleRule", 1)
        self.assertIn("index_root_group = 1", proof)
        self.assertNotIn("wire", proof.split("theorem stage2")[1])

    def test_changed_inputs_withhold_results(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from run_open import fingerprints, publish

        with TemporaryDirectory() as d:
            src = Path(d) / "Open.lean"
            result = Path(d) / "report.json"
            src.write_text("checked")
            report = {"sha256": fingerprints([src])}
            publish(result, report, [src])
            self.assertTrue(result.is_file())
            result.unlink()
            src.write_text("unchecked")
            with self.assertRaisesRegex(RuntimeError, "Open.lean"):
                publish(result, report, [src])
            self.assertFalse(result.exists())


if __name__ == "__main__":
    unittest.main()

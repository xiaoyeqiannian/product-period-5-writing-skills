"""Standard-library tests for the three optional helper scripts (no TeX needed)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))

import family  # noqa: E402
import inputs  # noqa: E402
import quantities  # noqa: E402


class InputsTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "project"
        self.root.mkdir()
        (self.root / "A").mkdir()
        for name, content in {
            "main.tex": "main",
            "A/part.tex": "part",
            "A/plot.png": "pixels",
        }.items():
            (self.root / name).write_text(content, encoding="utf-8")
        (self.root / "deps.mk").write_text(
            "sample.log sample.pdf : main.tex \\\n  A/part.tex \\\n  A/plot.png\n",
            encoding="utf-8",
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_delivers_recorded_inputs_and_manifest_inside_destination(self):
        dest = Path(self.temp.name) / "delivery"
        paths = inputs.deliver(self.root, dest)
        self.assertEqual(set(paths), {"main.tex", "A/part.tex", "A/plot.png"})
        self.assertTrue((dest / "main.tex").is_file())
        self.assertTrue((dest / "A" / "plot.png").is_file())
        manifest = json.loads((dest / inputs.MANIFEST_NAME).read_text(encoding="utf-8"))
        self.assertEqual(manifest["files"], paths)
        self.assertFalse((self.root / inputs.MANIFEST_NAME).exists())

    def test_accepts_external_dependency_makefile(self):
        deps = Path(self.temp.name) / "dependencies.d"
        deps.write_text("sample.log sample.pdf : main.tex\n", encoding="utf-8")
        dest = Path(self.temp.name) / "delivery-from-build"
        paths = inputs.deliver(self.root, dest, deps)
        self.assertEqual(set(paths), {"main.tex"})
        manifest = json.loads((dest / inputs.MANIFEST_NAME).read_text(encoding="utf-8"))
        self.assertEqual(manifest["recorded_in"], str(deps))

    def test_refuses_nonempty_destination(self):
        dest = Path(self.temp.name) / "delivery"
        dest.mkdir()
        (dest / "keep.txt").write_text("keep", encoding="utf-8")
        with self.assertRaises(ValueError):
            inputs.deliver(self.root, dest)
        self.assertTrue((dest / "keep.txt").exists())

    def test_refuses_escaped_and_missing_inputs(self):
        outside = Path(self.temp.name) / "outside.tex"
        outside.write_text("outside", encoding="utf-8")
        (self.root / "deps.mk").write_text("sample.log sample.pdf : ../outside.tex\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            inputs.deliver(self.root, Path(self.temp.name) / "delivery-escape")
        (self.root / "deps.mk").write_text("sample.log sample.pdf : missing.tex\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            inputs.deliver(self.root, Path(self.temp.name) / "delivery-missing")

    def test_absolute_project_path_becomes_relative_and_external_prefix_can_be_omitted(self):
        outside = Path(self.temp.name) / "Font Dir" / "My Font.ttf"
        outside.parent.mkdir()
        outside.write_text("font", encoding="utf-8")
        (self.root / "deps.mk").write_text(
            "sample.log sample.pdf : %s \\\n  %s\n" % (self.root / "main.tex", outside),
            encoding="utf-8",
        )
        dest = Path(self.temp.name) / "delivery-abs"
        paths = inputs.deliver(self.root, dest, omit_prefixes=[outside.parent])
        self.assertEqual(set(paths), {"main.tex"})
        self.assertTrue((dest / "main.tex").is_file())
        manifest = json.loads((dest / inputs.MANIFEST_NAME).read_text(encoding="utf-8"))
        self.assertEqual(manifest["omitted_inputs"], [str(outside)])


class QuantitiesTest(unittest.TestCase):
    def test_same_and_reordered_are_clean(self):
        left = "A = 1.20 mg\nB = 3.40 mg\n"
        self.assertEqual(list(quantities.compare(left, left)), [])
        self.assertEqual(list(quantities.compare(left, "B = 3.40 mg\nA = 1.20 mg\n")), [])

    def test_swap_is_reported_by_anchor(self):
        left = "S041 & 1681\nS042 & 1764\n"
        right = "S041 & 1764\nS042 & 1681\n"
        diffs = list(quantities.compare(left, right))
        self.assertEqual([d["anchor"] for d in diffs], ["S041", "S042"])
        self.assertEqual([d["fields"] for d in diffs], [["value"], ["value"]])

    def test_sign_unit_exponent_and_typography(self):
        self.assertEqual([d["fields"] for d in quantities.compare("A = 1 mg\n", "A = 1 g\n")], [["unit"]])
        self.assertEqual([d["fields"] for d in quantities.compare("A = -1 mg\n", "A = +1 mg\n")], [["sign"]])
        self.assertEqual([d["fields"] for d in quantities.compare("A = 1e-3 mg\n", "A = 1e+3 mg\n")], [["exponent"]])
        self.assertEqual(list(quantities.compare("A = 1 µg\n", "A = 1 μg\n")), [])
        self.assertEqual(list(quantities.compare("A = -1 mg\n", "A = −1 mg\n")), [])
        self.assertEqual([d["fields"] for d in quantities.compare("A = 1 mg\n", "A = 1 Mg\n")], [["unit"]])

    def test_rejects_duplicate_and_unbalanced_math(self):
        with self.assertRaises(ValueError):
            quantities.read("A = 1\nA = 2\n")
        with self.assertRaises(ValueError):
            quantities.read("A = $1.20 mg\n")
        with self.assertRaises(ValueError):
            quantities.read("A = 1 mg extra\n")


class FamilyTest(unittest.TestCase):
    def test_declarations_cover_four_faces(self):
        code = family.declarations(["R", "I", "B", "BI"])
        for face in ("R", "I", "B", "BI"):
            self.assertIn('"%s"' % face, code)
        self.assertIn(r"\DeclareFontFamily{TU}{proofroman}", code)
        self.assertIn(r"\renewcommand{\rmdefault}{proofroman}", code)

    def test_select_requires_permission_and_valid_names(self):
        self.assertEqual(family.select("engine", "unused", False, [["R", "I", "B", "BI"]]), "")
        with self.assertRaises(ValueError):
            family.select("engine", "unused", True, [["R", "R", "B", "BI"]])
        with self.assertRaises(ValueError):
            family.select("engine", "unused", True, [["R", "I", "B", "BI/x"]])


if __name__ == "__main__":
    unittest.main()

# SPDX-License-Identifier: Apache-2.0
import importlib.util
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('blueprint', Path(__file__).parents[2] / 'tools/build/blueprint.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class BlueprintTests(unittest.TestCase):
    def parse(self, text):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'Android.bp'
            p.write_text(text)
            return module.Blueprint(p)

    def test_selection_and_variables(self):
        p = self.parse('x = ["a.cc"]\nx += ["b.cc"]\ncc_defaults { name: "base", srcs: x + ["c.cc"], target: { darwin: { srcs: ["d.cc"], }, android: { srcs: ["no.cc"], }, }, }')
        self.assertEqual(p.property('base', 'srcs', ['target.darwin']), ['a.cc', 'b.cc', 'c.cc', 'd.cc'])

    def test_comments_in_strings(self):
        p = self.parse('/* hi */ cc_library { name: "x", srcs: ["//real", "a/*b*/"], } // hi')
        self.assertEqual(p.property('x', 'srcs'), ['//real', 'a/*b*/'])

    def test_unknown_source_is_not_silently_empty(self):
        p = self.parse('cc_library { name: "x", srcs: missing, }')
        with self.assertRaises(ValueError):
            p.property('x', 'srcs')

    def test_duplicates_rejected(self):
        with self.assertRaises(ValueError):
            self.parse('cc_library { name: "x", srcs: [], srcs: [], }')


if __name__ == '__main__':
    unittest.main()

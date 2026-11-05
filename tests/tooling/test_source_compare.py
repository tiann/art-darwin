# SPDX-License-Identifier: Apache-2.0
import importlib.util
from pathlib import Path
import tempfile
import unittest
spec = importlib.util.spec_from_file_location('compare_sources', Path(__file__).parents[2]/'tools/sources/compare_sources.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
class SourceCompareTests(unittest.TestCase):
    def test_dangling_links_are_not_missing(self):
        with tempfile.TemporaryDirectory() as d:
            a,b = Path(d)/'a',Path(d)/'b'; a.mkdir(); b.mkdir()
            for p in (a,b):
                (p/'dangling').symlink_to('absent'); (p/'regular').write_bytes(b'bytes')
            self.assertTrue(m.compare(a,b)['pass'])
            (b/'dangling').unlink(); (b/'dangling').symlink_to('different')
            self.assertEqual(m.compare(a,b)['different'],['dangling'])
    def test_bytes_and_inventory(self):
        with tempfile.TemporaryDirectory() as d:
            a,b = Path(d)/'a',Path(d)/'b'; a.mkdir(); b.mkdir()
            (a/'one').write_bytes(b'a');(b/'one').write_bytes(b'b')
            (a/'missing').write_bytes(b'a');(b/'extra').write_bytes(b'a')
            r=m.compare(a,b)
            self.assertFalse(r['pass']);self.assertEqual(r['different'],['one'])
            self.assertEqual(r['missing'],['missing']);self.assertEqual(r['extra'],['extra'])

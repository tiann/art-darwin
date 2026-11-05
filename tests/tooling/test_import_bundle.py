# SPDX-License-Identifier: Apache-2.0
import hashlib
import importlib.util
import io
from pathlib import Path
import tarfile
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('import_bundle', Path(__file__).parents[2] / 'tools/sources/import_bundle.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class ImportTests(unittest.TestCase):
    def archive(self, root, name='source.txt', link=None):
        archive = root / 'input.tar.gz'
        with tarfile.open(archive, 'w:gz') as tf:
            info = tarfile.TarInfo(name)
            info.mode = 0o644
            if link is not None:
                info.type = tarfile.SYMTYPE
                info.linkname = link
                tf.addfile(info)
            else:
                data = b'fixture\n'
                info.size = len(data)
                tf.addfile(info, io.BytesIO(data))
        return archive, module.sha256(archive)

    def test_extract_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            archive, digest = self.archive(root)
            dest = root / 'new'
            self.assertFalse(module.extract(archive, digest, dest)['executed'])
            self.assertEqual((dest / 'source.txt').read_bytes(), b'fixture\n')
            with self.assertRaises(FileExistsError):
                module.extract(archive, digest, dest)

    def test_wrong_hash(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            archive, _ = self.archive(root)
            with self.assertRaises(ValueError):
                module.extract(archive, '0' * 64, root / 'new')
            self.assertFalse((root / 'new').exists())

    def test_parent_traversal(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            archive, digest = self.archive(root, '../outside')
            with self.assertRaises(ValueError):
                module.extract(archive, digest, root / 'new')
            self.assertFalse((root / 'outside').exists())

    def test_escaping_link(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            archive, digest = self.archive(root, 'link', '../outside')
            with self.assertRaises((ValueError, tarfile.FilterError)):
                module.extract(archive, digest, root / 'new')
            self.assertFalse((root / 'new').exists())
            self.assertEqual(list(root.glob('.import-*')), [])

    def multi_archive(self, root, names):
        archive = root / 'multi.tar'
        with tarfile.open(archive, 'w') as tf:
            for name in names:
                info = tarfile.TarInfo(name)
                info.size = 1
                tf.addfile(info, io.BytesIO(b'x'))
        return archive, module.sha256(archive)

    def test_exact_selection(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            archive, digest = self.multi_archive(root, ['source/keep/a', 'source/keeper/b', 'source/drop/c'])
            result = module.extract(archive, digest, root / 'new', ['source/keep'])
            self.assertEqual(result['member_count'], 1)
            self.assertTrue((root / 'new/source/keep/a').exists())
            self.assertFalse((root / 'new/source/keeper').exists())

    def test_empty_selection(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            archive, digest = self.archive(root)
            with self.assertRaisesRegex(ValueError, 'selection is empty'):
                module.extract(archive, digest, root / 'new', ['absent'])

    def test_case_collision(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / 'CaseProbe').touch()
            if not (root / 'caseprobe').exists():
                self.skipTest('destination filesystem is case-sensitive')
            archive, digest = self.multi_archive(root, ['source/xt_MARK.h', 'source/xt_mark.h'])
            with self.assertRaisesRegex(ValueError, 'filesystem name collision'):
                module.extract(archive, digest, root / 'new')
            self.assertFalse((root / 'new').exists())
            self.assertEqual(list(root.glob('.import-*')), [])

    def test_selection_avoids_case_collision(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            archive, digest = self.multi_archive(root, ['source/xt_MARK.h', 'source/xt_mark.h'])
            result = module.extract(archive, digest, root / 'new', ['source/xt_MARK.h'])
            self.assertEqual(result['member_count'], 1)


if __name__ == '__main__':
    unittest.main()

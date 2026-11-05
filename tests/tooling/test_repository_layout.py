# SPDX-License-Identifier: Apache-2.0
"""Checkout-only guards for the repository layout and locked source identities."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]


class RepositoryLayoutTests(unittest.TestCase):
    def setUp(self):
        self.lock = json.loads((ROOT / 'sources.lock.json').read_text())

    def test_pinned_projects(self):
        self.assertEqual(self.lock['projects']['art']['revision'],
                         'aeeafbd459298788c7760f35d04e7c0568d192b5')
        self.assertEqual(self.lock['projects']['libcore']['revision'],
                         'df86e79006af58910105b1ce8b07de65a7eaf931')

    def test_shared_probe_identities(self):
        expected = {
            'tests/shared/E0Probe.java': '76509aee6f65eee9c0e09acafa224af9f2b1fd5522d0b10fcc2dc108c1ff5b75',
            'tests/shared/E0Probe.cc': '9c09910761d8c82c7fc2de9c9cc701c52f595347063e669a39421518b3bfb423',
        }
        self.assertEqual(self.lock['shared_probe']['source'], expected)
        for name, digest in expected.items():
            with self.subTest(path=name):
                self.assertEqual(hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), digest)

    def test_patch_identities_and_order(self):
        records = self.lock['source_patches']
        self.assertEqual([item['file'] for item in records], [
            'patches/highheap/0001-initial-v1.patch',
            'patches/highheap/0002-probe-v2.patch',
            'patches/darwin/0001-platform-and-abi.patch',
        ])
        for item in records:
            with self.subTest(path=item['file']):
                self.assertEqual(hashlib.sha256((ROOT / item['file']).read_bytes()).hexdigest(),
                                 item['sha256'])
        manifest = json.loads((ROOT / 'patches/darwin/manifest.json').read_text())
        self.assertEqual(manifest['patch_sha256'], records[-1]['sha256'])

    def test_tool_roots_outside_repository(self):
        scripts = [
            'sources/materialize_sources.py',
            'sources/export_darwin_patches.py',
            'sources/verify_core_sources.py',
            'macos/run_macos_probe.py',
            'macos/test_platform_sanitizers.py',
            'simulator/package_simulator.py',
            'simulator/run_simulator_probe.py',
        ]
        # Load definitions only: never call main, build, package, export or run a VM.
        # Isolated subprocesses also exercise each script's adjacent-module imports.
        code = (
            'import runpy, sys; from pathlib import Path; '
            'script = Path(sys.argv[1]); sys.path.insert(0, str(script.parent)); '
            'namespace = runpy.run_path(str(script), run_name="layout_check"); '
            'assert namespace["ROOT"] == Path(sys.argv[2]), namespace["ROOT"]'
        )
        with tempfile.TemporaryDirectory() as outside:
            for relative in scripts:
                with self.subTest(script=relative):
                    result = subprocess.run(
                        [sys.executable, '-I', '-B', '-c', code,
                         str(ROOT / 'tools' / relative), str(ROOT)],
                        cwd=outside, capture_output=True, text=True, timeout=10,
                    )
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == '__main__':
    unittest.main()

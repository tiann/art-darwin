#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare complete source bytes and symlink targets, including dangling links."""
import argparse
import hashlib
import json
import os
from pathlib import Path

def inventory(root):
    out = {}
    for base, dirs, files in os.walk(root, followlinks=False):
        for name in dirs[:]:
            path = Path(base) / name
            if path.is_symlink():
                out[str(path.relative_to(root))] = ('symlink', os.readlink(path))
                dirs.remove(name)
        for name in files:
            path = Path(base) / name
            if path.is_symlink():
                value = ('symlink', os.readlink(path))
            else:
                with path.open('rb') as stream:
                    value = ('file', hashlib.file_digest(stream, 'sha256').hexdigest())
            out[str(path.relative_to(root))] = value
    return out

def compare(left, right):
    if not left.is_dir() or not right.is_dir():
        raise ValueError('Both source roots must exist')
    a, b = inventory(left), inventory(right)
    result = {'left': str(left), 'right': str(right),
              'regular_files': sum(v[0] == 'file' for v in a.values()),
              'symlinks': sum(v[0] == 'symlink' for v in a.values()),
              'missing': sorted(a.keys() - b.keys()), 'extra': sorted(b.keys() - a.keys()),
              'different': sorted(k for k in a.keys() & b.keys() if a[k] != b[k])}
    result['pass'] = not any(result[k] for k in ('missing', 'extra', 'different'))
    return result

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('left', type=Path); p.add_argument('right', type=Path)
    args = p.parse_args(); result = compare(args.left, args.right)
    print(json.dumps(result, indent=2)); raise SystemExit(0 if result['pass'] else 1)

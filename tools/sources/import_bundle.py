#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Hash-verify and safely extract a peer archive into a new, independent path."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import tarfile
import tempfile
import unicodedata


def sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def extract(archive, expected, destination, include=()):
    if not hasattr(tarfile, 'data_filter'):
        raise RuntimeError('Python 3.12+ is required for safe tar extraction; use /opt/homebrew/bin/python3 on this Mac')
    archive = Path(archive).resolve(strict=True)
    destination = Path(destination).absolute()
    if len(expected) != 64 or any(c not in '0123456789abcdef' for c in expected):
        raise ValueError('expected SHA-256 must be 64 lowercase hex digits')
    actual = sha256(archive)
    if actual != expected:
        raise ValueError(f'archive hash mismatch: expected {expected}, actual {actual}')
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(f'refusing to overwrite {destination}')
    if not destination.parent.is_dir():
        raise FileNotFoundError('destination parent must already exist')
    with tarfile.open(archive, 'r:*') as tf:
        all_members = tf.getmembers()
        members = [m for m in all_members if not include or any(m.name == p.rstrip("/") or m.name.startswith(p.rstrip("/") + "/") for p in include)]
        if not members:
            raise ValueError("archive selection is empty")
        names = set()
        for m in members:
            p = PurePosixPath(m.name)
            if p.is_absolute() or '..' in p.parts or not p.parts:
                raise ValueError(f'unsafe archive path: {m.name!r}')
            if m.name in names:
                raise ValueError(f'duplicate archive member: {m.name!r}')
            names.add(m.name)
            if not (m.isfile() or m.isdir() or m.issym() or m.islnk()):
                raise ValueError(f'unsupported archive member type: {m.name!r}')
            if m.mode & 0o6000:
                raise ValueError(f'privileged archive member: {m.name!r}')
        stage = Path(tempfile.mkdtemp(prefix='.import-', dir=destination.parent))
        try:
            # Reject names that would alias on the destination filesystem before
            # extracting any source. Linux UAPI contains case-distinct filenames.
            probe = stage / '.CaseProbe-A'
            probe.write_bytes(b'')
            case_sensitive = not (stage / '.caseprobe-a').exists()
            probe.unlink()
            canonical = {}
            for m in members:
                key = unicodedata.normalize('NFC', str(PurePosixPath(m.name)))
                if not case_sensitive:
                    key = key.casefold()
                if key in canonical:
                    raise ValueError(f'filesystem name collision: {canonical[key]!r} and {m.name!r}')
                canonical[key] = m.name
            # Python's data filter rejects links escaping the extraction tree,
            # absolute links, devices and unsafe modes, including linked parents.
            tf.extractall(stage, members=members, filter='data')
            for p in stage.rglob('*'):
                if p.is_symlink():
                    target = p.resolve(strict=False)
                    if not target.is_relative_to(stage):
                        raise ValueError(f'link escapes destination: {p.relative_to(stage)}')
            os.rename(stage, destination)
        except BaseException:
            shutil.rmtree(stage)
            raise
    return {'archive': str(archive), 'sha256': actual, 'destination': str(destination),
            'member_count': len(members), 'archive_member_count': len(all_members), 'selection': list(include), 'extracted': True, 'executed': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('--sha256', required=True)
    parser.add_argument('--destination', required=True, type=Path)
    parser.add_argument('--include', action='append', default=[], help='exact member or directory subtree to extract')
    args = parser.parse_args()
    print(json.dumps(extract(args.archive, args.sha256, args.destination, args.include), indent=2))


if __name__ == '__main__':
    main()

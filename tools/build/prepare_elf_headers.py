#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Isolate pinned upstream ELF format declarations from Bionic's libc headers."""
import argparse
import hashlib
import json
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('aosp', type=Path)
parser.add_argument('output', type=Path)
args = parser.parse_args()
root, out = args.aosp, args.output
out.mkdir(parents=True, exist_ok=True)
receipt = []
files = {'elf.h': 'libc/include/elf.h', 'apple_elf/linux_elf.h': 'libc/kernel/uapi/linux/elf.h',
         'apple_elf/elf-em.h': 'libc/kernel/uapi/linux/elf-em.h'}
for arch in ('arm', 'arm64', 'x86', 'x86_64'):
    files['apple_elf/elf_' + arch + '.h'] = 'libc/include/bits/elf_' + arch + '.h'
for dest, relative in files.items():
    source = root / 'bionic' / relative
    data = source.read_bytes()
    text = data.decode()
    # Auxvec/hwcap are Linux runtime interfaces, not ELF format declarations.
    text = text.replace('#include <bits/auxvec.h>', '// Linux auxvec runtime declarations are not imported on Darwin.')
    for arch in ('arm', 'arm64', 'x86', 'x86_64'):
        text = text.replace('#include <bits/elf_' + arch + '.h>', '#include "apple_elf/elf_' + arch + '.h"')
    text = text.replace('#include <linux/elf.h>', '#include "apple_elf/linux_elf.h"')
    text = text.replace('#include <linux/elf-em.h>', '#include "apple_elf/elf-em.h"')
    text = text.replace('#include <linux/types.h>', '''// Fixed-width format types only; do not import Linux POSIX/libc types.
#include <stdint.h>
typedef uint16_t __u16; typedef int16_t __s16;
typedef uint32_t __u32; typedef int32_t __s32;
typedef uint64_t __u64; typedef int64_t __s64;''')
    target = out / dest
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text)
    receipt.append({'input': 'bionic/' + relative, 'input_sha256': hashlib.sha256(data).hexdigest(),
                    'output': dest, 'output_sha256': hashlib.sha256(target.read_bytes()).hexdigest()})
(out / 'elf-headers.json').write_text(json.dumps(receipt, indent=2) + '\n')

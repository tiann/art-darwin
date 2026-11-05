#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Fail-closed checks for E2 receipts. These checks do not execute ART."""
from pathlib import Path
import re

LIBRARIES = [
    'libart.dylib', 'libe0probe.dylib', 'libicu_jni.so', 'libjavacore.so',
    'libopenjdk.so', 'libopenjdkjvm.dylib', 'libicu.dylib', 'libicuuc.dylib',
    'libicui18n.dylib', 'libandroidio.dylib', 'libcrypto.dylib', 'libexpat.dylib',
    'libart_z.dylib',
]


def assess(result, log, run_id, installed, timed_out):
    installed = Path(installed).resolve()
    loaded = {}
    for name in LIBRARIES:
        candidates = [Path(p) for p in result.get('loaded_images', []) if Path(p).name == name]
        loaded[name] = (len(candidates) == 1 and
                        candidates[0].resolve() == installed / 'Frameworks' / name)
    config = re.search(r'E0_CONFIG image_less=true jit=false xint=true gc=SS '
                       r'read_barrier=false base=(0x[0-9a-f]+)', log)
    movement = re.search(r'E0_GC_OBSERVATION before=(0x[0-9a-f]+) '
                         r'after=(0x[0-9a-f]+) count=(\d+)->(\d+)', log)
    gc = None
    high_moving = False
    if config and movement:
        base = int(config[1], 16)
        before, after = int(movement[1], 16), int(movement[2], 16)
        count_before, count_after = int(movement[3]), int(movement[4])
        high_moving = (base > 0xffffffff and before != after and count_after > count_before and
                       all(base + 16384 <= p < base + 2**32 for p in (before, after)))
        gc = dict(heap_base=base, before=before, after=after,
                  count_before=count_before, count_after=count_after)
    options = result.get('options', [])
    required = ['-Xint', '-Xusejit:false', '-Xuseprofiledjit:false', '-Xgc:SS',
                '-Xnoimage-dex2oat', '-Xcheck:jni',
                '-Djava.class.path=' + str(installed / 'E0Probe.dex'),
                '-Djava.library.path=' + str(installed / 'Frameworks')]
    checks = {
        'completed': result.get('state') == 'completed',
        'run_identity': result.get('run_id') == run_id,
        'bundle_identity': Path(result.get('bundle', '.')).resolve() == installed,
        'return_code': type(result.get('return_code')) is int and result['return_code'] == 0,
        'probe_pass': result.get('probe_pass') is True,
        'host_page_size': result.get('page_size') == 16384,
        'runtime_options': all(o in options for o in required),
        'vm_created': 'ART_APPLE_VM_CREATE_OK' in log,
        'java_suite_pass': 'E0_PROBE_PASS mode=high' in log,
        'vm_destroyed': 'ART_APPLE_PROBE_EMBEDDED_PASS' in log,
        'high_heap_moving_gc': high_moving,
        'loaded_libraries': all(loaded.values()),
        'within_deadline': not timed_out,
    }
    return {'pass': all(checks.values()), 'checks': checks,
            'loaded_library_identity': loaded, 'moving_gc': gc}

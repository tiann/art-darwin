#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check native source selection against the verified Linux closure, not its OS flags."""
import argparse
import json
import re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
MODULES = {
 'icuuc':['libicuuc','libandroidicuinit','libicuuc_stubdata'], 'icui18n':['libicui18n'],
 'icu':['libicu_static'], 'icu_jni':['libicu_jni'], 'crypto':['libcrypto','bcm_object'],
 'expat':['libexpat'], 'fdlibm':['libfdlibm'], 'androidio':['libandroidio'],
 'javacore':['libjavacore'], 'openjdk':['libopenjdk'], 'openjdkjvm':['libopenjdkjvm'],
 'nativehelper':['libnativehelper','libnativehelper_compat_libc++'],
 'ziparchive':['libziparchive'], 'art_z':['libz']}
Z_OPT = {'adler32_simd.c','crc32_simd.c','crc_folding.c','fill_window_sse.c'}
UNAVAILABLE = {'EPoll.c','LinuxNativeDispatcher.c','LinuxWatchService.c'}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--build',default='build/macos')
    args=p.parse_args()
    metadata=ROOT/'vendor/core-native-manifest-v1/exports/core-native-manifest-v1/high/modules.json'
    modules={v['module']:v for v in json.loads(metadata.read_text()).values()}
    units=json.loads((ROOT/args.build/'compile_commands.json').read_text());report={}
    for target,names in MODULES.items():
        expected=set().union(*(set(modules[n]['direct_sources']) for n in names))
        excluded={s for s in expected if
          (target=='crypto' and s.endswith('.S')) or
          (target=='art_z' and Path(s).name in Z_OPT) or
          (target=='openjdk' and Path(s).name in UNAVAILABLE)}
        expected-=excluded
        expected={s.removeprefix('source/') for s in expected}
        actual=set();adapters=[]
        for u in units:
            if not re.search(r'CMakeFiles/'+re.escape(target)+r'\.dir/',u['command']):continue
            f=Path(u['file'])
            if f.is_relative_to(ROOT/'vendor/aosp'):actual.add(str(f.relative_to(ROOT/'vendor/aosp')))
            else:adapters.append(str(f.relative_to(ROOT)))
        report[target]={'pass':expected==actual,'source_count':len(actual),
            'missing':sorted(expected-actual),'unexpected':sorted(actual-expected),
            'explicit_platform_exclusions':sorted(excluded),'adapters':adapters}
    print(json.dumps(report,indent=2));raise SystemExit(0 if all(x['pass'] for x in report.values()) else 1)
if __name__=='__main__':main()

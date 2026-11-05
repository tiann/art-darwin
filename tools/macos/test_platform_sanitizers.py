#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build/run isolated native platform tests, not a sanitized ART VM."""
import json
import os
from pathlib import Path
import subprocess
import hashlib
ROOT=Path(__file__).resolve().parents[2]
CLANG='/Applications/Xcode.app/Contents/Developer/Toolchains/XcodeDefault.xctoolchain/usr/bin/clang++'
def main():
    sdk=subprocess.check_output(['/usr/bin/xcrun','--sdk','macosx','--show-sdk-path'],text=True).strip()
    results=[]
    out=ROOT/'build/platform-sanitizers';out.mkdir(parents=True,exist_ok=True)
    for sanitizer in ['address,undefined','thread']:
        exe=out/('futex-'+sanitizer.replace(',','-'))
        command=[CLANG,'-isysroot',sdk,'-mmacosx-version-min=14.4','-std=c++17','-O1','-g','-fno-omit-frame-pointer','-pthread',
                 '-DART_APPLE_FUTEX_TESTING=1','-I'+str(ROOT/'src/include'),
                 '-fsanitize='+sanitizer,str(ROOT/'src/platform/darwin/futex_darwin.cc'),
                 str(ROOT/'tests/native/platform_test.cc'),'-o',str(exe)]
        subprocess.run(command,check=True,cwd=ROOT)
        env=dict(os.environ,TSAN_OPTIONS='halt_on_error=1',ASAN_OPTIONS='abort_on_error=1',UBSAN_OPTIONS='halt_on_error=1')
        run=subprocess.run([str(exe)],cwd=ROOT,env=env,timeout=30,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        (out/(exe.name+'.log')).write_text(run.stdout)
        results.append({'sanitizer':sanitizer,'exit_code':run.returncode,'command':command,
                        'binary_sha256':hashlib.sha256(exe.read_bytes()).hexdigest(),
                        'execution_test':False,'log':str(out/(exe.name+'.log'))})
    (ROOT/'evidence/platform-sanitizers.json').write_text(json.dumps(results,indent=2)+'\n')
    print(json.dumps(results,indent=2))
    if any(r['exit_code']!=0 for r in results):raise SystemExit(1)
if __name__=='__main__':main()

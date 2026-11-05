#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Run the shared high-heap probe in a new isolated macOS data directory.

A failed startup is retained as failure, never promoted from host-only tests.
This is the E1 gate; host-only checks do not substitute for its real Java run.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import resource
import subprocess
import tempfile
ROOT=Path(__file__).resolve().parents[2]
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--build',default='build/macos')
    args=parser.parse_args();b=(ROOT/args.build).resolve()
    if not b.is_relative_to(ROOT/'build'):raise ValueError('build must be isolated under build/')
    inputs=ROOT/'inputs/core-r84/runtime-inputs'
    data=Path(tempfile.mkdtemp(prefix='runtime-',dir=b))
    for name in ['system','android-data','image-less']:(data/name).mkdir()
    env=dict(os.environ)
    env.update(ANDROID_ROOT=str(data/'system'),ANDROID_DATA=str(data/'android-data'),
               ANDROID_ART_ROOT=str(inputs/'apex/com.android.art'),
               ANDROID_I18N_ROOT=str(inputs/'apex/com.android.i18n'),
               ANDROID_TZDATA_ROOT=str(inputs/'apex/com.android.tzdata'),
               DYLD_LIBRARY_PATH=str(b/'lib'))
    jars=[inputs/'apex/com.android.art/javalib'/f'{x}.jar' for x in ['core-oj','core-libart','okhttp','bouncycastle','apache-xml']]
    jars += [inputs/'apex/com.android.i18n/javalib/core-icu4j.jar',inputs/'apex/com.android.conscrypt/javalib/conscrypt.jar']
    dex=ROOT/'vendor/highheap-probe-v2/probes/dex/E0Probe.dex'
    assert hashlib.sha256(dex.read_bytes()).hexdigest()=='85148386dcc8ab23652d6d7e59cc9cd87ee6cc2f94bee13e34f4d2ecd332c757'
    command=[str(b/'bin/art-vm-probe'),'-Xbootclasspath:'+':'.join(map(str,jars)),
             '-Ximage:'+str(data/'image-less/boot.art'),'-Xnoimage-dex2oat','-Xint',
             '-Xusejit:false','-Xuseprofiledjit:false','-Xgc:SS','-Xms16m','-Xmx128m','-Xcheck:jni',
             '-Djava.library.path='+str(b/'lib'),'-Djava.class.path='+str(dex)]
    # A startup crash must not create a huge core file; raw stderr/status suffice.
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    timed_out=False
    with (data/'run.log').open('w') as log:
        try:rc=subprocess.run(command,env=env,cwd=data,stdout=log,stderr=subprocess.STDOUT,timeout=30).returncode
        except subprocess.TimeoutExpired:rc=None;timed_out=True
    output=(data/'run.log').read_text()
    passed=rc==0 and 'E0_PROBE_PASS mode=high' in output and 'ART_APPLE_PROBE_PROCESS_PASS' in output
    native_libraries=sorted(f for f in (b/'lib').iterdir() if f.suffix in {'.so','.dylib'})
    runtime_data=sorted(f for f in inputs.rglob('*') if f.is_file() and f.suffix != '.jar')
    receipt={'command':command,'data':str(data),'exit_code':rc,'timed_out':timed_out,
             'E1_pass':passed,'timeout_seconds':30,
             'inputs':{str(f.relative_to(ROOT)):hashlib.sha256(f.read_bytes()).hexdigest() for f in jars+[dex,b/'bin/art-vm-probe']+native_libraries+runtime_data}}
    (data/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt,indent=2));print(output[-16000:])
    raise SystemExit(0 if passed else 1)
if __name__=='__main__':main()

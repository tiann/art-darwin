#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Reconstruct a fresh mutable source tree from verified private input bundles + patches.

Never overwrite an existing tree. Default: vendor/aosp. --destination permits a
second independent tree for reproduction checks. No source tree commands run.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from import_bundle import extract, sha256
ROOT=Path(__file__).resolve().parents[2]
EXTRA=['source/external/fdlibm','source/bionic/libc/include','source/bionic/libc/NOTICE',
 'source/bionic/libc/MODULE_LICENSE_BSD','source/bionic/README.md',
 'source/bionic/libc/kernel/uapi/linux/elf.h','source/bionic/libc/kernel/uapi/linux/elf-em.h',
 'source/bionic/libc/kernel/uapi/linux/types.h','source-lock.json','SHA256SUMS','contracts']
INPUTS=[('art-core-r84-source-v1.tar.gz','core-r84',[]),
 ('art-core-r84-deps-v1.tar.gz','deps-r84',[]),
 ('art-core-r84-native-extra-v2.tar.gz','native-extra-selected',EXTRA),
 ('art-core-r84-gtest-headers-v1.tar.gz','gtest-r84',[])]
def verify_files(directory,selected):
    count=0
    for line in (directory/'SHA256SUMS').read_text().splitlines():
        digest,name=line.split('  ',1)
        if selected and not any(name==p or name.startswith(p.rstrip('/')+'/') for p in selected):continue
        path=directory/name
        if not path.is_file() or sha256(path)!=digest:raise ValueError(f'bad pristine file: {path}')
        count+=1
    return count

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--destination',default='vendor/aosp')
    args=p.parse_args();destination=(ROOT/args.destination).absolute()
    if not destination.is_relative_to(ROOT/'vendor') or '..' in destination.parts:raise ValueError('destination must be inside vendor/')
    if destination.exists() or destination.is_symlink():raise FileExistsError(destination)
    lock=json.loads((ROOT/'sources.lock.json').read_text())
    archives={a['name']:a for a in lock['archives']};receipt=[]
    for archive,directory,selection in INPUTS:
        path=ROOT/'incoming'/archive;record=archives[archive]
        if path.stat().st_size!=record['bytes'] or sha256(path)!=record['sha256']:raise ValueError(f'archive identity: {path}')
        target=ROOT/'vendor'/directory
        if not target.exists():extract(path,record['sha256'],target,selection)
        receipt.append({'archive':archive,'files_verified':verify_files(target,selection)})
    stage=Path(tempfile.mkdtemp(prefix='.materialize-',dir=ROOT/'vendor'))
    try:
        for _,directory,_ in INPUTS:
            subprocess.run(['/bin/cp','-cR',str(ROOT/'vendor'/directory/'source')+'/.',str(stage)],check=True)
        for record in lock['source_patches']:
            patch=ROOT/record['file']
            if sha256(patch)!=record['sha256']:raise ValueError(f'patch identity: {patch}')
            # The lock lists patches in application order, not alphabetic order.
            strip='-p2' if '/highheap/' in record['file'] else '-p1'
            prefix=str(stage.relative_to(ROOT))
            subprocess.run(['/usr/bin/git','apply','--check',strip,'--directory='+prefix,str(patch)],cwd=ROOT,check=True)
            subprocess.run(['/usr/bin/git','apply',strip,'--directory='+prefix,str(patch)],cwd=ROOT,check=True)
        for item in json.loads((ROOT/'patches/darwin/manifest.json').read_text())['files']:
            if sha256(stage/item['path'])!=item['after_sha256']:raise ValueError('reproduced source mismatch: '+item['path'])
        os.rename(stage,destination)
    except BaseException:
        shutil.rmtree(stage)
        raise
    print(json.dumps({'destination':str(destination),'inputs':receipt,'patched':True,'compiled':False},indent=2))
if __name__=='__main__':main()

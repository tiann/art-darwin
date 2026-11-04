#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Package only the isolated Simulator build; no IPA, upload, or JIT entitlements."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import uuid
import tarfile
from simulator_evidence import LIBRARIES
ROOT=Path(__file__).resolve().parents[1]
def sha(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def main():
    lock=json.loads((ROOT/'sources.lock.json').read_text())
    archive_record=next(a for a in lock['archives'] if a['name']=='art-core-r84-data-v1.tar.gz')
    archive=ROOT/'incoming'/archive_record['name']
    if sha(archive)!=archive_record['sha256'] or archive.stat().st_size!=archive_record['bytes']:
        raise ValueError('frozen core input archive changed')
    with tarfile.open(archive,'r:gz') as tar:
        internal=tar.extractfile('SHA256SUMS').read().decode()
    verified_inputs={}
    for line in internal.splitlines():
        digest,name=line.split('  ',1)
        if not name.startswith('runtime-inputs/'):continue
        path=ROOT/'inputs/core-r84'/name
        if sha(path)!=digest:raise ValueError('frozen core input changed: '+name)
        verified_inputs[name]=digest
    for name,digest in lock['shared_probe']['source'].items():
        if sha(ROOT/name)!=digest:raise ValueError('shared probe source changed: '+name)
    build=ROOT/'build/simulator';origin=build/'bin/ArtLab.app'
    package=build/'packages'/str(uuid.uuid4()).upper();package.mkdir(parents=True)
    app=package/'ArtLab.app';shutil.copytree(origin,app)
    frameworks=app/'Frameworks';frameworks.mkdir(exist_ok=True)
    for name in LIBRARIES:shutil.copy2(build/'lib'/name,frameworks/name)
    images=[app/'ArtLab']+[frameworks/n for n in LIBRARIES];platforms={};links={};architectures={}
    for path in images:
        arch=subprocess.check_output(['lipo','-archs',str(path)],text=True).strip()
        if arch!='arm64':raise ValueError('not native arm64: '+str(path))
        architectures[str(path.relative_to(app))]=arch
        output=subprocess.check_output(['xcrun','vtool','-show-build',str(path)],text=True)
        if 'platform IOSSIMULATOR' not in output:raise ValueError(f'not Simulator Mach-O: {path}')
        platforms[str(path.relative_to(app))]=output
        deps=subprocess.check_output(['otool','-L',str(path)],text=True)
        # The first line is the inspected file's absolute name, not a dependency.
        if str(ROOT) in '\n'.join(deps.splitlines()[1:]):raise ValueError('unbundled absolute dependency')
        links[str(path.relative_to(app))]=deps
    for name,digest in verified_inputs.items():
        destination=app/name;destination.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(ROOT/'inputs/core-r84'/name,destination)
        if sha(destination)!=digest:raise ValueError('copied input changed: '+name)
    dex=ROOT/'vendor/highheap-probe-v2/probes/dex/E0Probe.dex'
    if sha(dex)!='85148386dcc8ab23652d6d7e59cc9cd87ee6cc2f94bee13e34f4d2ecd332c757':raise ValueError('shared DEX changed')
    shutil.copy2(dex,app/'E0Probe.dex');shutil.copy2(ROOT/'sources.lock.json',app/'sources.lock.json')
    notices=app/'notices';notices.mkdir()
    components=['art','libcore','libcore/ojluni','art/openjdkjvm','libnativehelper','system/libbase',
        'system/logging','system/libziparchive','external/icu','external/boringssl','external/expat',
        'external/fdlibm','external/zlib','external/fmtlib','external/lz4','external/lzma',
        'external/cpu_features','external/dlmalloc','system/unwinding']
    for component in components:
        source=ROOT/'vendor/aosp'/component
        for candidate in ['NOTICE','LICENSE','LICENSE.txt','COPYING']:
            path=source/candidate
            if path.is_file():shutil.copy2(path,notices/(component.replace('/','_')+'_'+candidate))
    own_sources=subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard'],cwd=ROOT,text=True).splitlines()
    identity={'git_head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
       'source_hashes':{n:sha(ROOT/n) for n in own_sources if (ROOT/n).is_file()},
       'verified_runtime_inputs':verified_inputs,
       'cmake_cache_sha256':sha(build/'CMakeCache.txt'),'compile_commands_sha256':sha(build/'compile_commands.json'),
       'dex_sha256':sha(dex),'scope':'arm64 Simulator single VM interpreter-only SS; not physical device'}
    (app/'build-identity.json').write_text(json.dumps(identity,indent=2)+'\n')
    for path in images[1:]:subprocess.run(['codesign','--force','--sign','-',str(path)],check=True,capture_output=True)
    subprocess.run(['codesign','--force','--sign','-',str(app)],check=True,capture_output=True)
    subprocess.run(['codesign','--verify','--deep','--strict',str(app)],check=True)
    manifest={'app':str(app),'libraries':LIBRARIES,'platforms':platforms,'architectures':architectures,'link_dependencies':links,
      'files':{str(p.relative_to(app)):sha(p) for p in app.rglob('*') if p.is_file()},
      'signed':'ad-hoc simulator only; no JIT entitlement','E2_pass':False}
    (package/'package.json').write_text(json.dumps(manifest,indent=2)+'\n')
    (build/'latest-package.json').write_text(json.dumps({'manifest':str(package/'package.json')},indent=2)+'\n')
    print(json.dumps({'app':str(app),'manifest':str(package/'package.json'),'files':len(manifest['files'])},indent=2))
if __name__=='__main__':main()

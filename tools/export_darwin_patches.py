#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Export only the recorded Mac-owned changes, relative to the verified Linux v2 overlay."""
from pathlib import Path
import difflib
import hashlib
import json
ROOT=Path(__file__).resolve().parents[1]
FILES='''art/libartbase/base/globals.h
art/libartbase/base/stl_util.h
art/libartbase/base/endian_utils.h
art/libprofile/profile/profile_compilation_info.cc
art/runtime/signal_set.h
art/runtime/base/mutex.h
art/runtime/base/mutex-inl.h
art/runtime/thread.cc
art/runtime/thread_list.cc
art/runtime/arch/arm64/context_arm64.h
art/runtime/arch/arm64/context_arm64.cc
art/runtime/jit/jit.cc
art/runtime/monitor_pool.h
art/runtime/entrypoints/quick/quick_alloc_entrypoints.cc
art/runtime/entrypoints/quick/quick_trampoline_entrypoints.cc
art/runtime/arch/arm64/instruction_set_features_arm64.cc
art/runtime/interpreter/mterp/nterp.cc
art/runtime/nterp_helpers.cc
art/runtime/native_stack_dump.cc
art/sigchainlib/sigchain.cc
system/core/libutils/include/utils/RWLock.h
system/unwinding/libbacktrace/BacktraceMap.cpp
external/zlib/zutil.h
art/openjdkjvm/OpenjdkJvm.cc
libcore/luni/src/main/native/Portability.h
libcore/luni/src/main/native/AsynchronousCloseMonitor.cpp
libcore/ojluni/src/main/native/linux_close.cpp
libcore/ojluni/src/main/native/UNIXProcess_md.c
libcore/ojluni/src/main/native/FileDescriptor_md.c
libcore/luni/src/main/native/libcore_io_Linux.cpp
libcore/luni/src/main/native/android_system_OsConstants.cpp
art/libartbase/base/time_utils.cc
system/libbase/cmsg.cpp
art/libnativeloader/native_loader.cpp'''.splitlines()
BASES=['highheap-probe-v2','highheap-initial-v1','core-r84','deps-r84','native-extra-selected','gtest-r84']
def sha(data):return hashlib.sha256(data).hexdigest()
def main():
    patch=[];files=[]
    for name in FILES:
        before=next((ROOT/'vendor'/b/'source'/name for b in BASES if (ROOT/'vendor'/b/'source'/name).is_file()),None)
        if before is None: raise ValueError(f'missing pristine source: {name}')
        a=before.read_bytes();b=(ROOT/'vendor/aosp'/name).read_bytes()
        if a==b:continue
        patch.append('diff --git a/'+name+' b/'+name+'\n')
        patch.extend(difflib.unified_diff(a.decode().splitlines(True),b.decode().splitlines(True),
                                         fromfile='a/'+name,tofile='b/'+name))
        files.append({'path':name,'base_source':str(before.relative_to(ROOT)),
                      'before_sha256':sha(a),'after_sha256':sha(b)})
    out=ROOT/'patches/darwin';out.mkdir(parents=True,exist_ok=True)
    data=''.join(patch).encode();(out/'0001-platform-and-abi.patch').write_bytes(data)
    (out/'manifest.json').write_text(json.dumps({'base':'r84 + highheap initial v1 + increment v2',
      'patch_sha256':sha(data),'files':files},indent=2)+'\n')
    print(json.dumps({'files':len(files),'bytes':len(data),'sha256':sha(data)}))
if __name__=='__main__':main()

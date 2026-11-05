# Sources and boundary

Original harness, build integration and tests are Apache-2.0. AOSP component sources and patches retain their upstream licenses/notices; this repository does not relicense imported code. Preserve known provenance gaps without expanding legal review into a bring-up prerequisite.

Pinned inputs:
- platform/art: aeeafbd459298788c7760f35d04e7c0568d192b5 (Android 13 android-13.0.0_r84).
- platform/libcore: df86e79006af58910105b1ce8b07de65a7eaf931.
- Frozen reference ROM logical tree: e02bb49421c0fee0356de810237128ef1e0279d87a8a85b3a3612f0ab17b96d5. Original bytes are read-only inputs, not patches or relabeled host executables.

The user-designated Linux peer verified the original DEX/AOT inventory and is supplying source/data archives with exact hashes. Received archives must be verified and safely extracted before use. Dependency locks and generated-header inputs will be recorded as received.

Public source-level references include ART object_reference/ObjPtr/ShadowFrame/GC/runtime/core-JNI/NativeBridge implementations, Apple arm64 ABI documentation, XNU mach_loader hard-pagezero requirements and ld64 options. These are acknowledged source references, not a claim of an unread-source development process.

No original LinuxRunner executor, Linux ABI, fakefs or runtime bridge source is permitted in the input closure or App. No full-ROM/native guest ELF/OAT execution is part of the host ART target.

## Received inputs and reproducible port (2026-11-04)

`sources.lock.json` records every private archive's byte length and SHA-256,
upstream revisions, ordered high-heap/Darwin patches and the common probe DEX/source
identities. Original archives are in ignored `incoming/`; pristine verified trees
in ignored `vendor/{core-r84,deps-r84,native-extra-selected,gtest-r84}`; mutable
sources in `vendor/aosp`. `tools/sources/materialize_sources.py` verifies the archives and
internal file manifests, clones a new tree and applies the ordered patches.

The full Bionic UAPI extraction was rejected on case-insensitive APFS because
case-distinct upstream names alias (for example xt_CONNMARK/xt_connmark). The
original archive remained valid. All archive bytes were verified, then only the
fdlibm/libc-declaration/ELF-header whitelist was extracted. Do not use the rejected
`vendor/native-extra-r84` tree. Generated isolated ELF declarations retain notices
and are not Bionic system-header replacements or an imported Linux runtime.

Mac-owned patches are exported relative to the Linux v2 overlay, with exact
before/after hashes in `patches/darwin/manifest.json`. High-heap patches remain
separate under `patches/highheap`; originals and failed builds/runs remain ignored.
`src/platform/darwin/fault_handler_arm64_darwin.cc` and `palette_darwin.cc` are explicitly
AOSP-derived adapters retaining upstream headers. New synchronization, native ABI
packing, build integration, tools and tests are original Apache-2.0 code. The
shared `tests/shared/E0Probe.*` are the Linux peer's original experiment fixtures,
preserved byte-for-byte; they intentionally depend on private ART C++ interfaces.

Referenced interfaces: AOSP r84 build/source declarations; public Linux futex
operation semantics for ART's native wait protocol; Apple's arm64 calling
convention, pthread/Mach/signal APIs and SDK headers. No neo/LinuxRunner futex,
executor, ABI or bridge implementation was used for this port.

The metadata-only `art-core-native-manifest-v1` archive and its 85 internal files
were verified locally. It records the peer's accepted release/debug core-native
closure (19 modules, 904 TUs each; 2,363 input hashes checked on Linux), not Apple
compile settings or a host-execution claim. Its private source commit is
`5ecdd63dce4f4fcc8ce625de9f89c4a619ecdc78`. The archive identity is locked; no
peer ELF or toolchain binary is imported into the Apple target.

The E1 core build now reuses the pinned ICU (including init/shim/stubdata), BoringSSL,
Expat, fdlibm and zlib implementations, retaining all imported notices. libcore
luni remains AOSP Apache-2.0; ojluni/OpenjdkJvm retain their upstream GPL/Classpath
exception notices. Apple code changes are exported rather than silently relabeled.
The explicit unavailable-JNI adapter uses the pinned JNI signatures and original
exception-only boundary code; it is not a copy of a Linux runtime implementation.
SDK CoreFoundation is used by OpenJDK's existing Darwin string normalization path.

E2 preserves the same locked native/data inputs and unchanged peer Java/JNI
fixture. The additional Simulator SDK adapters use public Mach `vm_region_recurse_64`
and UIKit scene APIs, not code from neo or LinuxRunner. The core-native metadata
remains a source-selection cross-check; its Linux compile flags are not reused
as Apple flags. The package retains upstream notice files and archive/input hashes;
local Simulator signing is not public distribution or a completed legal review.

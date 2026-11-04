# Sources and boundary

Original harness, build integration and tests are Apache-2.0. AOSP component sources and patches retain their upstream licenses/notices; this repository does not relicense imported code. Preserve known provenance gaps without expanding legal review into a bring-up prerequisite.

Pinned inputs:
- platform/art: aeeafbd459298788c7760f35d04e7c0568d192b5 (Android 13 android-13.0.0_r84).
- platform/libcore: df86e79006af58910105b1ce8b07de65a7eaf931.
- Frozen reference ROM logical tree: e02bb49421c0fee0356de810237128ef1e0279d87a8a85b3a3612f0ab17b96d5. Original bytes are read-only inputs, not patches or relabeled host executables.

The user-designated Linux peer verified the original DEX/AOT inventory and is supplying source/data archives with exact hashes. Received archives must be verified and safely extracted before use. Dependency locks and generated-header inputs will be recorded as received.

Public source-level references include ART object_reference/ObjPtr/ShadowFrame/GC/runtime/core-JNI/NativeBridge implementations, Apple arm64 ABI documentation, XNU mach_loader hard-pagezero requirements and ld64 options. These are acknowledged source references, not a claim of an unread-source development process.

No original LinuxRunner executor, Linux ABI, fakefs or runtime bridge source is permitted in the input closure or App. No full-ROM/native guest ELF/OAT execution is part of the host ART target.

# Current status

Updated 2026-11-04. E0–E2 implementation started at the user's request in this independent directory. **No E0/E1/E2 acceptance yet.**

| Stage | Current state | Required evidence |
| --- | --- | --- |
| E0 | Linux peer preparing pinned source/dependency inputs and real-ART high-heap implementation in /data/art-apple-e0. | Actual managed addresses >4 GiB; image-less, JIT disabled, switch interpreter; object/array/field/exception/reflection/thread/monitor/reference CAS/moving GC/JNI roots+callback tests. |
| E1 | Mac build and Darwin port preparation. No ART build/run yet. | Native macOS arm64 execution of the matched core/DEX/JNI suite, no guest ELF/OAT execution, no generated executable code. |
| E2 | Not built or run. | Same suite in a dedicated arm64 iOS Simulator App, separate bundle/data, identity-matched executable and receipts. |

Physical-device work remains deferred. E3 guest-native bridging and E4 multi-VM/zygote are not part of this request. None of these experiments accepts neo P0–P3.

The original neo repository, ROM, prepared roots, old data and comparison App remain untouched. Source-level references are AOSP, Apple public ABI/XNU sources and the user-authorized project contracts; no old runtime implementation is imported.

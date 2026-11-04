# E0–E2 execution contract

## Ownership

Linux: pinned source closure, stock control baseline, high-address object-reference/GC implementation, common Java/JNI probes.
Mac: independent build system, Darwin platform layer, Apple ABI/static JNI entrypoints, macOS harness and dedicated Simulator App. Coordinate edits to shared ART headers/runtime configuration before changing them.

## Runtime configuration

- Native arm64 Apple Mach-O, one ART VM. No JIT, profile JIT, dex2oat subprocess or imported executable guest OAT.
- C++ switch interpreter and image-less bootstrap. This does not eliminate static JNI/stack/quick-entrypoint ABI work.
- Core DEX and native libraries must be version-matched. Native core ART private ABI components are rebuilt, not treated as arbitrary guest JNI.
- All supported managed spaces use the explicit high-heap encoding contract; null, bounds, poisoning, forwarding, atomic references, roots and GC writeback must agree. Native metadata/function pointers stay native pointers.
- No low-4-GiB workaround, x86_64-only demonstration, disabled GC, toy reference codec, or unimplemented native method silently accepted.

## Tests

The same Java/JNI fixture source is used for the stock Linux control, high-heap Linux, macOS and Simulator. Record source/artifact hashes, environment, exact runtime options, actual heap ranges, interpreter/JIT state, raw logs and exit/result status.

Cases: primitive/reference fields, nulls, arrays, inheritance/dispatch, reflection, exceptions, Java monitors and threads, AtomicReference CAS, forced moving GC, weak references, JNI local/global/weak roots, JNI callback/reentry and exception propagation. Test high heap allocation and GC after startup, not only address arithmetic in isolation.

Normal GC and thread operation are required. Separate host-platform unit tests from genuine ART tests. Never relabel a smaller test as the common suite.

## Promotion

E0: actual modified ART high-heap execution with the semantic suite.
E1: native macOS arm64 run with matched libraries and explicit no-JIT evidence.
E2: actual independent arm64 Simulator run of the same suite, with installed/build identity checked. An SDK build or host probe does not pass E2.

Keep failed cases and diagnostic logs. Do not increase deadlines to turn failures into passes. Save an independently reproducible commit at verified checkpoints.

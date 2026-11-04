# E0–E2 execution contract

## Ownership

Linux: pinned source closure, stock control baseline, high-address object-reference/GC implementation, common Java/JNI probes.
Mac: independent build system, Darwin platform layer, Apple ABI/static JNI entrypoints, macOS harness and dedicated Simulator App. Coordinate edits to shared ART headers/runtime configuration before changing them.

## Runtime configuration

- Native arm64 Apple Mach-O, one ART VM. No JIT, profile JIT, dex2oat subprocess or imported executable guest OAT.
- C++ switch interpreter and image-less bootstrap. This does not eliminate static JNI/stack/quick-entrypoint ABI work.
- Core DEX and native libraries must be version-matched. Native core ART private ABI components are rebuilt, not treated as arbitrary guest JNI.
- Collector configuration: genuine SemiSpace moving collection (`-Xgc:SS`), no `ART_USE_READ_BARRIER` or `ART_READ_BARRIER_TYPE_IS_*` definitions (not definitions equal to zero). Keep GC, reference processing, write/card barriers and static generic-JNI/invoke/callee-save stubs. No claim for concurrent-copying/read-barrier support.
- Single-VM managed spaces occupy one high-address window no larger than 4 GiB. Reference 0 is null; a non-null reference is `uint32_t(pointer - heap_base)`; the first base page is never used for objects. The base is fixed before first managed allocation and immutable thereafter. HeapReference/StackReference/GcRoot stay four bytes, and poisoning/CAS/forwarding all use the same encoding. Native metadata and entrypoints remain full pointers.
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

## Apple port details and explicit limits

`ART_USE_CXX_INTERPRETER` is not a controlling macro in r84 and is not defined
by this recipe. Actual switch selection comes from `-Xint`/forced interpretation
and no read barriers: `IsNterpSupported` requires a read barrier, and
`CanRuntimeUseNterp` rejects interpret-only mode. Runtime probe assertions, not
build labels, are the final evidence.

Apple arm64 uses 16 KiB host pages. The heap window code obtains the actual page
size from `sysconf`, keeps its first page unallocated, aligns every owned mapping
and uses an exclusive upper bound. MonitorPool's malloc-backed 4 KiB logical
chunks are distinct from these mapping pages.

The Darwin futex-shaped interface is an ART-internal native wait API, not guest
Linux syscall emulation. Private WAIT/WAIT_BITSET/WAKE/WAKE_BITSET/REQUEUE are
implemented; shared/PI/other operations fail. Pthread cancellation cannot leave
stack waiters linked. It is not async-signal-safe and does not support virtual
fork/multiple VMs. Absolute realtime waits use the realtime condition deadline;
relative waits use a fixed monotonic deadline, never repeated full timeouts.

Static assembly spelling conversion does not establish an ABI port by itself.
The native-call state machine packs Apple stack arguments at natural widths,
while the ART managed quick ABI retains its own slots and encoded references.
Native metadata/entrypoints stay full pointers. arm64e pointer authentication is
not supported by the current signal-context adapter. The separate native ABI
fixture is not a substitute for the shared Java/JNI suite.

The real VM runner always preserves failure exit/timeout and uses a fresh isolated
Android data directory with a fixed 30-second bound. The native macOS CTest suite now
includes this actual E1 gate as a separate test. It never prints the process-pass
marker if JNI creation, Java probe or VM destruction fails.


Darwin core-native OS boundaries are explicit: unsupported Linux-only APIs throw,
not no-op. Source/flag selection uses pinned Android.bp and verified Linux metadata,
with OS-target changes recorded in CoreNative.cmake and the Darwin patch manifest.
BoringSSL uses upstream Darwin OPENSSL_NO_ASM; portable zlib retains full compression
semantics. ICU's real AOSP data initializer is enabled, not replaced with stub data.

E2 uses a standard UIKit scene lifecycle with one background runner and at most
one ART VM per process; scene reconnection never recreates the VM. The App embeds
the same C++ VM harness and unmodified Java/JNI fixture. Native libraries have
bundle-relative Mach-O rpaths and are all rebuilt for the Simulator SDK. The
receipt captures loaded-image paths before VM destruction, then publishes success
only after `DestroyJavaVM` returns successfully. The host runner verifies unique
run identity, native-library locations, installed bytes and real high-heap movement.
The 30-second run deadline is separate from Simulator OS boot setup. Failed
receipts are never overwritten or accepted by increasing that deadline.

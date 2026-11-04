# Current status

Updated 2026-11-04. Independent workspace: `/Users/weishu/dev/github/art-apple`.
**Linux E0 is validated in the agreed scope. Apple E1 and Simulator E2 are not accepted.**

| Stage | Current evidence | Remaining gate |
| --- | --- | --- |
| E0 | User-designated Linux peer ran the same real-ART probe on stock, high-heap release, and high-heap debug + heap poisoning; all exited 0. Source patches, common DEX/JNI source and original receipts received and SHA-256 verified here. | Scope remains one VM, SemiSpace, no read barrier, image-less, no JIT/AOT; no claim for another collector, old images or zygote/multi-VM. |
| E1 | Native arm64 C++ and static entrypoints compile; strict `libart.dylib` link and dyld load pass. Real VM startup reaches `Runtime::Start → InitNativeMethods`, then fails on absent `libicu_jni.so`. | Build matching ICU/libjavacore/libopenjdk/libopenjdkjvm and dependencies; run the complete shared probe, including actual moving GC/JNI on Apple. |
| E2 | Not built or run. No experimental App/device created. | Independent arm64 iOS Simulator App `dev.twoyi.artlab`, identical suite and installed/build identity receipts. |

Physical-device work remains deferred. E3 guest-native bridging and E4 multi-VM/zygote are outside this request. This does not change neo P0–P3 acceptance.

## Linux E0 receipts (peer execution, not local Mac execution)

ART upstream `aeeafbd459298788c7760f35d04e7c0568d192b5`, libcore
`df86e79006af58910105b1ce8b07de65a7eaf931`. Peer high-heap source checkpoint
`e79fd579f07e7deba052f6bb5ffa8bbef4fc6053`, final evidence checkpoint
`0582ddcf81b983318169e2dab209ce8a87f4a51c`; no push.

- Stock control: SS moved `0x12ca0a98 → 0x1ac00418`, GC count `0 → 1`.
- High release: window `[0x797571c00000, 0x797671c00000)`; object moved
  `0x797575ca1a50 → 0x79757dc01418`, GC count `0 → 1`, exit 0.
- High debug + poisoning: window `[0x741ea9400000, 0x741fa9400000)`; object
  moved `0x741ead4a1bc0 → 0x741eb5401418`, GC count `0 → 1`, exit 0.
  Preprocessor receipt has NDEBUG/DEBUG absent, ART_HEAP_POISONING=1,
  ART_HEAP_BASE_RELATIVE=1, SS=1 and read-barrier macros absent.
- Identical probe DEX SHA-256:
  `85148386dcc8ab23652d6d7e59cc9cd87ee6cc2f94bee13e34f4d2ecd332c757`.
- Probe covers fields/arrays, reflection/annotation proxies, exceptions, monitors/
  threads, reference and long CAS, mixed JNI args, roots across moving GC, weak
  collection, callbacks and attach/detach of a native thread.

Verified original logs/manifests are in `vendor/highheap-probe-v2/evidence/` and
`vendor/e0-debug-receipt-v3/evidence/`. Archive identities are versioned in
`sources.lock.json`; original logs, binaries and imported trees remain ignored.
Earlier stock/proxy/large-object failures were retained by the Linux peer.

## Apple implementation checkpoint

- Actual host page size and `kPageSize`: 16384. Linux remains 4096. Native malloc
  monitor chunks stay logically 4096 so 28-bit monitor IDs retain their layout;
  no page-size or ID assertion was weakened.
- Linux-owned heap reference and retained-window allocation patches applied
  unchanged. Apple host tests observe window `[0x7000000000, 0x7100000000)`,
  reserved first page, file offsets, reservation transfer, and PROT_NONE release.
  These are mapping tests, **not managed-GC proof**.
- 227 runtime C++ objects, three static arm64 entrypoint objects, foundation
  libraries, nativehelper, real signal chaining and a Mach map adapter build.
  `libart.dylib` links without `-undefined dynamic_lookup`, loads via dyld and
  reports zero VMs through `JNI_GetCreatedJavaVMs`. `libe0probe.dylib` and the
  real VM runner also link. No full VM success is inferred from this.
- Darwin wait/wake/requeue and bitset/realtime deadlines use real pthread waits,
  exact affected-waiter counts, serialized compare/enqueue and timeout cleanup.
  No park/no-op fallback. ASan+UBSan and TSan pass for this **standalone native
  synchronization test**, not for the complete ART runtime.
- Native Mach scheduling replaces the upstream fake priority cache. Actual
  signal-handler chaining and Mach VM map lookup pass host tests. Current-thread
  stack diagnostics work; remote native unwinding explicitly reports unsupported.
- Apple fixed-prototype JNI stack packing handles natural-size narrow arguments
  and independent GPR/FPR overflow. A static native caller reaches a compiler-built
  mixed-signature function successfully. This does not yet validate ART's entire
  generic JNI transition/GC/exception machinery.
- Upstream assembly is expanded as text and adapted to Mach-O symbol/relocation/
  CFI spelling, with notices and generation receipts. No ELF is executed or
  runtime-generated executable closure produced. nterp/JIT/subprocess paths
  outside the selected contract fail explicitly.
- All seven frozen core JARs pass the actually built ART DexFileLoader verifier.
  DEX parsing is not Java execution.

Host CTest: **6/6**, including **14 Python tooling tests**, synchronization,
native-call ABI, Darwin services, dylib load and heap-window mapping. Receipts:
`evidence/ctest-final-checkpoint-v2.log` (rebuilt after the assembly-definition
configuration fix), `evidence/platform-sanitizers.json`,
`evidence/dex-verify-1.log`, `evidence/build-platform-7.log` and subsequent runner
build logs. The second fresh source reconstruction in `vendor/aosp-repro-v2`
exactly matches all 41,218 regular files and symlink targets. The first comparison
exposed an omitted `thread_list.cc` patch export (fixed) and dangling-symlink
comparison errors; its failed receipt is retained. Receipts are in
`evidence/source-reproduction*.json`; this is source reproduction, not a second
independent runtime execution.

### Actual Apple VM attempts — both failures

1. `evidence/run-macos-probe-1.log`: reached the high window/image-less startup,
   then the upstream Darwin LP64 `ResetQuickAllocEntryPoints` fatal branch;
   early abort did not finish before the fixed 30-second deadline. Terminated
   and preserved, not a performance result or pass.
2. Enabled the existing normal allocation-entrypoint tables specifically for the
   now-built Apple arm64 stubs. `evidence/run-macos-probe-2.log`: reached native
   initialization and failed explicitly loading absent `libicu_jni.so`, exit 1,
   no timeout. `JNI_CreateJavaVM` has **not returned success** and the shared
   Java probe has **not run successfully on Apple**.

The low-address sentinel-page reservation warning is retained (hard pagezero
makes that optional diagnostic address unavailable); it is not a managed-heap
fallback. The managed window stays high.

## Next work

1. Build matching core JNI closure, starting with ICU JNI and its checked-in shim,
   `libandroidicuinit` and stub-data dependencies, then javacore/openjdk/openjdkjvm.
   Use upstream Darwin `OPENSSL_NO_ASM`, not Linux generated assembly. Precise Linux
   source/define/include/compiler-dependency metadata has arrived: the archive
   and 85 internal hashes passed verification (19 modules / 904 TUs per profile).
2. Run `tools/run_macos_probe.py` unchanged, repair actual failures and retain logs.
   Expand ABI validation to the real ART callback/exception/GC transitions.
3. Only after E1 succeeds, create the dedicated E2 Simulator/App and run the same
   suite with installed binary identity checked. No physical device work.

Original neo repository, ROM/prepared roots, old data and comparison App are
untouched by this experiment. No old runtime implementation imported. No push
or publication.

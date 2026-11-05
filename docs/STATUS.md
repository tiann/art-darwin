# Current status

Updated 2026-11-05. Independent workspace: `/Users/weishu/dev/github/art-apple`.
**E0, macOS arm64 E1 and arm64 Simulator E2 are validated in the agreed single-VM scope.**

| Stage | Current evidence | Remaining gate |
| --- | --- | --- |
| E0 | User-designated Linux peer ran the same real-ART probe on stock, high-heap release, and high-heap debug + heap poisoning; all exited 0. Source patches, common DEX/JNI source and original receipts received and SHA-256 verified here. | Scope remains one VM, SemiSpace, no read barrier, image-less, no JIT/AOT; no claim for another collector, old images or zygote/multi-VM. |
| E1 | Native macOS arm64, matched Mach-O core JNI, complete unchanged shared Java/JNI probe PASS; actual SS moving GC above 4 GiB, JNI_CreateJavaVM and DestroyJavaVM succeed, exit 0. | Release/RelWithDebInfo single-VM scope only. Apple debug/poison not executed; Linux-only OS APIs remain explicit limitations below. |
| E2 | Independent arm64 Simulator App `dev.twoyi.artlab` runs the identical Java/JNI suite; actual high-heap SS movement, VM creation/destruction, probe return 0, installed-file and loaded-library identities verified. | No remaining agreed Simulator gate. Apple debug/poison and physical devices have not been executed; broad OS/framework compatibility remains outside scope. |

Physical-device work remains deferred. E3 guest-native bridging and E4 multi-VM/zygote are outside this request. This does not change neo P0–P3 acceptance.

## Post-layout runtime verification (2026-11-05)

Runtime source checkpoint: `25427d4312ec05978e23bfd55714bc520ad092f6`.
The user explicitly requested macOS execution and a new dedicated Simulator;
no runtime code or acceptance condition changed.

- macOS rebuild and native-source verification pass; CTest passes 9/9, including
  28 Python tests and the real E1 gate. Receipt:
  `build/macos/runtime-9x863cz2/receipt.json`, exit 0, no timeout. SS moves
  `0x70040a4850 -> 0x700c004190`, GC count `0 -> 1`; VM creation/destruction pass.
- New independent **ART Apple E2**, iPhone 17 / iOS 27.2, UUID
  `32F15815-B37F-4294-ABAA-02441618D573`. The missing old UUID was not reused.
  Its exact device record is preserved in
  `evidence/runtime-check-20261105044801Z/simulator-device.previous.json`;
  the explicit replacement and new record are retained beside it. No other
  device, App or data was modified.
- Actual E2 run **8737DD0F-EF8D-472E-94C6-C0FEB0FAB6A0** passes with return code 0,
  no timeout and all 13 evidence checks true. Installed hashes match all 53
  package files; all 13 loaded native libraries are bundle-local. The unchanged
  image-less/no-JIT/SS/no-read-barrier configuration moves
  `0x70040a5d10 -> 0x700c004190`, count `0 -> 1`. VM destruction completes;
  the UIKit App remains alive, not an App process-exit claim.
- Both executions retain the 30-second VM deadline. The existing sentinel-page,
  intentional image-less startup, absent optional DEX metadata and upstream
  shutdown-thread diagnostics remain visible in the original logs.
- Raw E2 receipt/logs:
  `evidence/e2-runs/8737DD0F-EF8D-472E-94C6-C0FEB0FAB6A0/`.
  Build/run logs, device transition and summary:
  `evidence/runtime-check-20261105044801Z/`; `artlab-pass.png` is a direct
  Simulator framebuffer capture showing the App's E2 PASS screen.
  This resolves the missing-device blocker for the new run only; the earlier
  refused attempt below remains preserved. No physical-device result is claimed.

## Repository layout checkpoint (2026-11-05)

The earlier E0–E2 execution receipts below remain the acceptance record. This
checkpoint reorganizes repository paths, not runtime semantics or stage scope.
See [Repository guide](REPOSITORY.md) for the new entry points and ownership.

- 40 files moved into `app/simulator`, `src/harness`, `src/platform/darwin`,
  `tests/{native,tooling,shared}` and `tools/{sources,build,macos,simulator}`.
  All 25 existing native/header/fixture/manifest source files and all four patch
  files (including the Darwin hash manifest) retain identical bytes. Existing
  Python code changes are path substitutions only. The source lock changes only
  the two shared-probe path keys, not their hashes, revisions or patch order.
- Fresh reconstruction into `vendor/aosp-layout-repro-20261105` exactly matches
  `vendor/aosp`: 41,218 regular files and 349 symlink targets.
- Reconfigured/rebuilt macOS passes 9/9 CTest, including 28 Python tooling tests
  and the real E1 VM gate. Receipt: `build/macos/runtime-_ahisl35/receipt.json`;
  exit 0, no timeout, SS moves `0x70040a4850 -> 0x700c004190`, count `0 -> 1`,
  and VM creation/destruction completes with the unchanged 30-second deadline.
- Simulator configure/build, core-source verification and signed 53-file
  packaging pass. **No new E2 App execution completed:** the recorded dedicated
  UUID `B4252472-76D1-4EB2-B472-7CD9E7B90CAA` is absent from the device inventory.
  The unchanged identity guard exits 1 before install/launch. No replacement
  device, other App, timeout extension or guard bypass was used; the old device
  record and `latest-run.json` remain unchanged.
- Logs, before/after hashes, tool-path diff and device diagnostic are retained in
  `evidence/repository-layout-20261105043213Z/`. This is a validated layout/macOS
  regression and Simulator build/package checkpoint, not a new E2 run or any
  physical-device claim. Existing inputs, builds and original receipts were not
  deleted; build caches and the latest-package pointer were refreshed normally.

## Simulator E2 execution (2026-11-05)

E1 checkpoint was committed as `60f710b6d6c89c2ee04f7260251bdb461eb611e5`
before the independent E2 work began.

- Dedicated Simulator **ART Apple E2**, UUID `B4252472-76D1-4EB2-B472-7CD9E7B90CAA`,
  iPhone 17 / iOS 27.2, bundle **dev.twoyi.artlab**. No neo/comparison simulator,
  bundle, data, physical device or distribution signing was used.
- First actual PASS: `A2E3994B-EB4A-4439-A7DF-023E1B3B6466`; repeat with the
  fail-closed evidence validator: `B82A00AE-3016-44CD-85D5-DB6BB3B9EEFB`.
  Both have `probe_return_code=0`, `timed_out=false` at the unchanged 30-second
  deadline. `JNI_CreateJavaVM`, the unchanged shared Java/JNI suite and
  `DestroyJavaVM` all complete. **The UIKit App stays alive; this is an embedded
  probe return, not a claim that the App process exited 0.**
- Window `[0x7000000000, 0x7100000000)`, pages 16384. In both runs SS moves
  `0x70040a5d10 -> 0x700c004190`, GC count `0 -> 1`. The same configuration
  assertions check image-less, forced interpretation, no JIT and SS/no-RB.
- Each run verifies all **53 installed files** against the signed package and
  all **13 loaded native libraries** against that installed bundle's Frameworks
  directory. All 14 Mach-O images (App + 13 libraries) are native arm64 and carry
  `IOSSIMULATOR` platform identity; no guest ELF, DYLD environment injection or
  generated executable closure is used. Signing is local ad hoc, no entitlements;
  all library rpaths are bundle-relative (`evidence/e2-platform-audit.json`).
- `tools/simulator/package_simulator.py` checks the frozen data archive and internal hashes,
  the shared Java/JNI sources and DEX, copies original notices, and retains native
  platform/link identities and source/build hashes. `tools/simulator/run_simulator_probe.py`
  uses only the recorded dedicated UUID, fresh per-run data and unique receipts.
  Negative unit tests reject stale/partial results, missing or external libraries,
  nonmoving/low heaps, missing configuration, failed destruction and timeouts.
- Raw results: `evidence/e2-runs/<run-id>/{start,result,receipt}.json`, `run.log`;
  build/package attempts: `evidence/{configure,build,package,run}-e2-*.log`.
  `build/simulator/latest-{package,run}.json` point to the latest immutable package
  and receipt. These generated inputs/products/logs remain outside Git.
- Source reconstruction into `vendor/aosp-e2-repro` matches all **41,218 regular
  files and 349 symlink targets**; see `evidence/source-reproduction-e2-compare.json`.
  This checks reproduction, not a second independent build. The 34-file Darwin
  patch manifest and source lock are versioned. `evidence/core-sources-e2.json`
  confirms the Simulator's native source sets against the received Linux manifest,
  with the same documented OS-target exclusions as E1.
- Shared-source macOS regression rebuilt and passed **9/9 CTest**, including the
  genuine E1 VM gate and **24 Python tooling tests**:
  `evidence/ctest-e2-macos-regression.log`. Those host unit tests are not relabeled
  as Simulator execution; E2 rests on the actual App runs above.

### E2 fixes and retained failures

The Simulator SDK lacks `sys/user.h`, `mach/mach_vm.h` and `net/if_arp.h`.
The native adapters now use SDK-available `vm_region_recurse_64`, guard the absent
headers and retain an unsupported sentinel for ARPHRD_ETHER. Bootstrap JNI bare
library names resolve via Mach-O `@rpath`; libraries are bundled, not searched in
an unrelated filesystem. Static Apple ABI, high-heap encoding and the shared
probe are unchanged from the validated configuration.

The first App attempt `8CC00CB4-BE8D-4504-87DD-D6B48616CC4F` failed before ART:
UIKit's scene-lifecycle requirement trapped. Its absent-result 30-second timeout
receipt and original crash report remain under that run directory. A real
`UISceneDelegate` and scene manifest fixed the lifecycle; no assertion was disabled
and no deadline was extended. Earlier SDK compile/link failures remain in the
build logs. Optional low-page sentinel and upstream thread-shutdown warnings are
retained in successful runs, as in E1.

## macOS E1 execution (2026-11-05)

- `evidence/run-macos-probe-4.log`: first complete run, exit 0, no timeout.
- `evidence/run-macos-probe-5.log`: repeat after real monotonic/CPU clock integration
  and explicit rejection of out-of-scope process APIs; exit 0, no timeout.
- Actual high window `[0x7000000000, 0x7100000000)`, host pages 16384.
  SS moved `0x70040a4850 → 0x700c004190`, GC count `0 → 1` in both runs.
- Same locked DEX/source as Linux, unchanged. The suite checks forced interpretation,
  no JIT or boot image, SS/no-RB, fields/arrays/reflection/annotation proxies,
  exceptions, monitors/managed threads, CAS, local/global/weak JNI roots across
  moving GC, callbacks, and native-thread attach/detach.
- Every run creates fresh isolated data and retains its command, all core native
  library/input hashes, log, exit and original **30-second** VM deadline.
- Pinned core JNI links strictly, without dynamic-lookup unresolved-symbol escape:
  ICU common 198 + initialization 2 + stubdata 1, ICU i18n 240, ICU JNI 13, checked-in
  shim 1, javacore 21, OpenJDK 57 original TUs + explicit Linux-API rejection adapter,
  OpenjdkJvm 1, nativehelper 7, BoringSSL 229 real C TUs (`OPENSSL_NO_ASM`), fdlibm 80,
  Expat 3 and portable zlib 16. `tools/sources/verify_core_sources.py` checks exact source sets
  against received metadata with deliberate OS-target differences recorded.
- ICU data initialization is explicitly enabled with `AOSP_ICU_INIT=1`; it reads
  frozen ICU 70.1/TZ 2022a files. Native ICU, pipe and actual clock tests are distinct
  from the Java acceptance run.
- Source reconstruction: `vendor/aosp-e1-repro`, full byte/symlink comparison in
  `evidence/source-reproduction-e1-compare.json`; original source hashes + 32-file
  Darwin patch manifest remain versioned. Earlier failed exports/builds/runs remain.

### E1 boundaries, not full Android compatibility

`libcore.io.Linux` now calls native Darwin APIs for the selected portable paths;
it is **not** a guest Linux ABI bridge. Linux netlink/packet addresses, capabilities,
prctl, splice, sendfile, posix_fallocate, Linux peer-credential/multicast variants,
NIO epoll/inotify/Linux filesystem dispatcher and fork/exec/process control are not
implemented and throw `UnsupportedOperationException`. Missing SDK constants use
explicit -1 sentinels, never invented Linux numeric values or success-zero flags.
Other broad libcore networking/filesystem APIs are not covered by the shared suite.
Upstream non-Bionic fdsan behavior is not Android ownership enforcement. The pipe2
adapter is not fork-atomic; fork is unsupported. Full Conscrypt native/TLS, framework,
zygote/multi-VM, old .art/.oat images, alternate collectors and performance claims
remain outside this acceptance.

The first pass exposed upstream approximate/unimplemented Apple CPU clocks; the
repeat uses actual `clock_gettime` monotonic/thread/process clocks, tested separately.
The optional low-address sentinel warning and upstream shutdown-thread warning are
retained; both runs actually return from `DestroyJavaVM` and exit normally. This is
not physical-device or Simulator execution.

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

Prior host-only checkpoint CTest: **6/6**, including **14 Python tooling tests**, synchronization,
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

### Earlier Apple VM attempts — failures retained

1. `evidence/run-macos-probe-1.log`: reached the high window/image-less startup,
   then the upstream Darwin LP64 `ResetQuickAllocEntryPoints` fatal branch;
   early abort did not finish before the fixed 30-second deadline. Terminated
   and preserved, not a performance result or pass.
2. Enabled the existing normal allocation-entrypoint tables specifically for the
   now-built Apple arm64 stubs. `evidence/run-macos-probe-2.log`: reached native
   initialization and failed explicitly loading absent `libicu_jni.so`, exit 1,
   no timeout. At this checkpoint `JNI_CreateJavaVM` had not returned success.
3. ICU compiled but initially missed `AOSP_ICU_INIT`: native data test failed with
   U_FILE_ACCESS_ERROR. Enabling the actual Android-host initializer passed data
   loading; `run-macos-probe-3.log` then failed on absent javacore. These failures
   are not relabeled by the later complete runs.

The low-address sentinel-page reservation warning is retained (hard pagezero
makes that optional diagnostic address unavailable); it is not a managed-heap
fallback. The managed window stays high.

## Handoff

The requested independent E0-E2 experiment is complete in the stated single-VM
SS/no-RB/interpreter-only scope. E1 has its separate checkpoint; this E2 checkpoint
includes the App, packaging/runner, reproducible patches and receipt references.
Reproduction commands are in README. Do not automatically advance into E3 guest
JNI bridging, E4 multi-VM/zygote, full framework, performance claims or physical
hardware. None of these results promote neo P0-P3 acceptance.

Original neo repository, ROM/prepared roots, old data and comparison App are
untouched by this experiment. No old runtime implementation imported. No push
or publication.

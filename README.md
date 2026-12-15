# ART on Apple

> 简体中文简介：运行在 macOS / iOS 上的 Android Runtime（仅解释器、不生成可执行代码）

An isolated Android 13 r84 ART portability experiment for Apple arm64.

The target is a genuine native, interpreter-only ART runtime with a high-address managed heap, matching core Java/JNI libraries, and no executable code generation. It is not a new DEX interpreter, an ARM emulator, or a claim of Android Framework compatibility.

Current evidence and unfinished gates: [docs/STATUS.md](docs/STATUS.md).
Implementation/validation contract: [docs/IMPLEMENTATION.md](docs/IMPLEMENTATION.md).
Input provenance and reuse boundaries: [docs/SOURCES.md](docs/SOURCES.md).

Downloaded sources live under `vendor/`; runtime data under `inputs/`; builds and raw receipts under `build/` and `evidence/`. These are intentionally not committed. Reproducible source locks, patches, build recipes and original tests are versioned.

## Repository layout

```text
app/simulator/        UIKit App entry point and bundle manifest
src/harness/          Shared VM harness and native DEX inspection tool
src/platform/darwin/  Darwin platform adapters
src/include/          Port headers and isolated compatibility declarations
patches/              Ordered high-heap and Darwin source overlays
cmake/                Upstream source selection and native build recipes
tests/shared/         Unchanged cross-platform Java/JNI acceptance fixture
tests/native/         Native platform and ABI tests
tests/tooling/        Python build and evidence-validator unit tests
tools/                sources/, build/, macos/, simulator/ workflows
```

See [Repository guide](docs/REPOSITORY.md) for ownership, tool entry points and
local artifact retention. Existing build directories must be reconfigured after
this layout change; the old flat tool paths are not compatibility entry points.

Tooling tests can run without downloaded AOSP inputs, Xcode or a VM:

```sh
python3 -B -m unittest discover -s tests/tooling -p 'test_*.py' -v
```

## Reproduce the current macOS checkpoint

Use the verified private archives already in `incoming/` (transfer codes are
one-time, not download URLs). Xcode, CMake/Ninja and Python 3.12+ are required.

Import runtime data separately with `tools/sources/import_bundle.py` from the locked
`art-core-r84-data-v1.tar.gz` into `inputs/core-r84`; import the locked high-heap
v2 probe archive into `vendor/highheap-probe-v2`. All supplied archives and every
extracted internal file must be hash-verified. Do not extract the complete Linux
UAPI onto case-insensitive APFS; the source materializer applies the whitelist.

```sh
# Only when vendor/aosp does not exist; never overwrites an existing source tree.
/opt/homebrew/bin/python3 tools/sources/materialize_sources.py
/opt/homebrew/bin/cmake -S . -B build/macos -G Ninja \
  -DCMAKE_BUILD_TYPE=RelWithDebInfo -DCMAKE_OSX_DEPLOYMENT_TARGET=14.4 \
  -DPython3_EXECUTABLE=/opt/homebrew/bin/python3
/opt/homebrew/bin/ninja -C build/macos -j 6
/opt/homebrew/bin/ctest --test-dir build/macos --output-on-failure
/opt/homebrew/bin/python3 tools/macos/test_platform_sanitizers.py
```

```sh
# This is the real E1 gate, now also included in the native macOS CTest suite.
# It writes a fresh build/macos/runtime-*/ directory and retains logs/identity/status.
/opt/homebrew/bin/python3 tools/macos/run_macos_probe.py
```

E1 is backed by actual Java/GC/JNI execution, not merely host tests/dylib loading.
E2 has also passed in a dedicated arm64 Simulator. See status for the exact
acceptance and unsupported API boundaries.

## Reproduce Simulator E2

Use the same verified source/data/probe imports as E1. This builds for the
Simulator SDK, not macOS or a physical iPhone. Do not run the cross-built native
CTest binaries directly on macOS; the real E2 gate is the installed UIKit App.

```sh
/opt/homebrew/bin/cmake -S . -B build/simulator -G Ninja \
  -DCMAKE_SYSTEM_NAME=iOS -DCMAKE_OSX_SYSROOT=iphonesimulator \
  -DCMAKE_OSX_ARCHITECTURES=arm64 -DCMAKE_OSX_DEPLOYMENT_TARGET=17.4 \
  -DCMAKE_BUILD_TYPE=RelWithDebInfo -DPython3_EXECUTABLE=/opt/homebrew/bin/python3
/opt/homebrew/bin/ninja -C build/simulator -j 6 artlab e0probe icu_jni javacore openjdk
/opt/homebrew/bin/python3 tools/sources/verify_core_sources.py --build build/simulator
/opt/homebrew/bin/python3 tools/simulator/package_simulator.py
/opt/homebrew/bin/python3 tools/simulator/run_simulator_probe.py
```

The current runner requires the installed iOS 27.2 Simulator runtime and iPhone 17
device type. On first use it creates **ART Apple E2**, stores its UUID only in
`build/simulator-device.json`, and rejects a differently named/replaced device.
If the recorded device is missing or renamed, it fails before installation;
restore an explicitly designated ART device rather than retargeting another App.
It never targets the ambiguous `booted` selector or an existing neo App. Bundle:
`dev.twoyi.artlab`; signing: ad hoc Simulator only, no JIT entitlements/upload.

Packaging verifies locked input hashes and native arm64/Simulator Mach-O platform
identities. Execution verifies installed file hashes, all loaded core libraries,
the unchanged shared suite and high-heap moving GC. `build/simulator/latest-run.json`
points to the raw receipt; all failures retain separate run IDs. The probe has the
same 30-second deadline as E1. A successful embedded probe returns 0 after VM
destruction, while UIKit remains alive; no App process-exit or device claim.

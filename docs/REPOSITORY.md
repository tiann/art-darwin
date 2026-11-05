# Repository guide

This repository separates the Apple port, source overlays, execution harnesses
and validation tools. The E0–E2 acceptance scope is unchanged; read
[STATUS.md](STATUS.md) for execution evidence and
[IMPLEMENTATION.md](IMPLEMENTATION.md) for the runtime contract.

## Versioned code and ownership

| Path | Responsibility |
| --- | --- |
| `src/platform/darwin/` | Native Darwin adapters linked into ART and core JNI. |
| `src/include/` | Port headers and isolated compatibility declarations; include spellings remain stable. |
| `src/harness/art_vm_probe.cc` | VM lifecycle and shared-probe invocation, used by macOS and the Simulator App. |
| `src/harness/dex_check.cc` | Upstream DEX loading and verification only, not a Java execution gate. |
| `app/simulator/` | UIKit entry point and `Info.plist` for `dev.twoyi.artlab`. |
| `cmake/` and `CMakeLists.txt` | Apple builds, pinned upstream source selection and CTest registration. |
| `patches/highheap/` | Linux-owned high-heap reference and GC overlays; coordinate changes with the designated peer. |
| `patches/darwin/` | Mac-owned upstream platform and ABI overlay plus its before/after hash manifest. |
| `tests/shared/` | Byte-identical Linux-supplied Java/JNI fixture; source hashes remain locked. |
| `tests/native/` | Native synchronization, ABI, library, heap mapping and core-native tests. |
| `tests/tooling/` | Python tooling, archive safety, layout and evidence-validator tests. |

Patch order and revisions are authoritative in `sources.lock.json`, not directory
sort order. See [Patch maintenance](../patches/README.md) and
[Input provenance](SOURCES.md). Imported source notices and licenses are retained.

## Tool entry points

Run the documented workflow commands from the repository root. Scripts that need
the root locate it from their own file path, not the caller's working directory.
Files are grouped by workflow; their existing command-line arguments are unchanged.

| Directory | Tools |
| --- | --- |
| `tools/sources/` | `import_bundle.py`, `materialize_sources.py`, `compare_sources.py`, `export_darwin_patches.py`, `verify_core_sources.py` |
| `tools/build/` | `blueprint.py`, `prepare_apple_asm.py`, `prepare_elf_headers.py`, `run_generator.py` — invoked by CMake. |
| `tools/macos/` | `run_macos_probe.py` for E1; `test_platform_sanitizers.py` for standalone native synchronization tests. |
| `tools/simulator/` | `package_simulator.py`, `run_simulator_probe.py`, and their `simulator_evidence.py` validator. |

The previous flat `tools/*.py` paths have moved into these directories. Root-level
`probes/` moved to `tests/shared/`; flat C++ and Python tests moved to
`tests/native/` and `tests/tooling/`. Re-run the relevant CMake configure command
in [README](../README.md) before building or using an existing CTest configuration.
No forwarding scripts or duplicate fixture copies are kept.

## Validation layers

- Python tests: `python3 -B -m unittest discover -s tests/tooling -p 'test_*.py' -v`.
  They need Python 3.12+ but no downloaded sources or native runtime. Layout tests
  check pinned revisions, patch/probe identities and relocated tool root discovery.
- Native macOS: configure and build `build/macos`, then run CTest. The
  `darwin-art-vm` test is the genuine E1 Java/GC/JNI gate; the other native tests
  and Python tests do not replace it.
- Simulator: cross-build `build/simulator`, verify source selection, package, then
  run the installed App on the dedicated Simulator. A build or package alone is
  not E2, and Simulator binaries must not be run as macOS test executables.
- Source reproduction: materialize into a new directory beneath `vendor/`, then
  compare it with `vendor/aosp` using `tools/sources/compare_sources.py`. Never
  overwrite the working source tree. Byte equality is not a second runtime run.

The full E1 and E2 commands remain in [README](../README.md). Physical devices,
guest JNI bridging, zygote and multi-VM work remain outside this repository's
validated scope.

## Local inputs and retained artifacts

These ignored directories deliberately keep their existing paths:

| Path | Contents and retention |
| --- | --- |
| `incoming/` | Private, hash-locked archives; not public download URLs. |
| `downloads/` | Local download staging, if used. |
| `vendor/` | Verified pristine inputs, patched build sources, peer receipts and reproduction trees. |
| `inputs/` | Frozen runtime data copied from verified inputs. |
| `build/` | Native builds, fresh VM data, immutable Simulator packages and latest-result pointers. |
| `evidence/` | Original success/failure logs, source comparisons and validation receipts. |

Ignored does not mean disposable: `build/` also contains runtime receipts and the
dedicated Simulator UUID; `vendor/` includes original peer evidence. Do not use
`git clean -fdx` as repository tidying. Keep failed runs and original receipts,
and do not rewrite old receipts to reflect new source paths. A fresh checkout
requires the private inputs described in [SOURCES.md](SOURCES.md); it is not a
self-contained public build distribution.

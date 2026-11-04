# ART on Apple

An isolated Android 13 r84 ART portability experiment for Apple arm64.

The target is a genuine native, interpreter-only ART runtime with a high-address managed heap, matching core Java/JNI libraries, and no executable code generation. It is not a new DEX interpreter, an ARM emulator, or a claim of Android Framework compatibility.

Current evidence and unfinished gates: [docs/STATUS.md](docs/STATUS.md).
Implementation/validation contract: [docs/IMPLEMENTATION.md](docs/IMPLEMENTATION.md).
Input provenance and reuse boundaries: [docs/SOURCES.md](docs/SOURCES.md).

Downloaded sources live under `vendor/`; runtime data under `inputs/`; builds and raw receipts under `build/` and `evidence/`. These are intentionally not committed. Reproducible source locks, patches, build recipes and original tests are versioned.

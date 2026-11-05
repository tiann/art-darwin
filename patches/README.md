# Patch maintenance

Patches remain separated by ownership and are applied to the locked r84 sources.
Directory names and patch bytes are stable across the repository layout change.
The ordered `source_patches` list in `../sources.lock.json` is authoritative:

1. `highheap/0001-initial-v1.patch` — Linux-owned initial high-heap implementation.
2. `highheap/0002-probe-v2.patch` — Linux-owned incremental overlay.
3. `darwin/0001-platform-and-abi.patch` — Mac-owned platform and Apple ABI overlay.

Do not reorder, squash or regenerate the Linux overlays during Mac maintenance.
Coordinate overlapping ART headers and GC/runtime configuration with the designated
Linux owner before editing them. Original AOSP notices and licenses remain intact.

## Reconstruct and compare

`tools/sources/materialize_sources.py` verifies private archive identities,
internal file hashes and patch hashes, applies the sequence, then checks the
Darwin after-hash manifest. It accepts only a fresh destination under `vendor/`.
The high-heap archives use strip level 2 and Darwin uses level 1; the materializer
handles this distinction.

From the repository root, using a destination that does not already exist:

```sh
python3 tools/sources/materialize_sources.py --destination vendor/aosp-layout-check
python3 tools/sources/compare_sources.py vendor/aosp-layout-check vendor/aosp
```

## Export a Darwin change

`tools/sources/export_darwin_patches.py` exports only its recorded Mac-owned file
set from `vendor/aosp`, relative to the verified Linux v2 overlay and pristine
inputs. It writes the Darwin patch and `darwin/manifest.json`; it does not update
`sources.lock.json` automatically. Deliberate source changes require updating the
locked patch digest, reconstructing a fresh tree and repeating the applicable
native and VM gates. Do not re-export patches merely to reorganize repository paths.

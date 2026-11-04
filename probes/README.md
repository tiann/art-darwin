# Shared E0/E1/E2 fixture

`E0Probe.java` and `E0Probe.cc` are preserved byte-for-byte from the user-designated
Linux peer's `art-highheap-probe-v2` package. New experiment code is Apache-2.0.
The pinned DEX is ignored under `vendor/highheap-probe-v2/probes/dex/`, SHA-256
`85148386dcc8ab23652d6d7e59cc9cd87ee6cc2f94bee13e34f4d2ecd332c757`.

The C++ fixture reads raw object addresses/configuration through the matching
ART private ABI. It must be rebuilt with the same source, representation and
configuration as ART; it is not an arbitrary portable guest JNI library.

Linux stock/high-release/high-debug-poison receipts are described in
`docs/STATUS.md`. Building `libe0probe.dylib` on Mac is not a Java run. A passing
host native ABI or heap-window unit test is not this shared suite.

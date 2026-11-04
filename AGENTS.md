# ART on Apple — isolated E0–E2 laboratory

Read docs/STATUS.md first. This is a separate experimental repository, not neo P0–P3 acceptance.

- New original code is Apache-2.0. Imported AOSP sources retain their original notices/licenses.
- Pin ART aeeafbd459298788c7760f35d04e7c0568d192b5 and libcore df86e79006af58910105b1ce8b07de65a7eaf931.
- Never copy/link original LinuxRunner executor, Linux ABI, fakefs, runtime bridge or old backend.
- Do not modify neo-twoyi, the original AOSP tree, ROM, prepared root, old data or comparison App.
- No host JIT, executable runtime-generated closures, native execution of guest ELF/OAT, or fabricated success.
- Initial target: native Apple arm64, single VM, C++ switch interpreter, image-less startup, matching core JNI.
- E0 requires real ART execution with heap addresses above 4 GiB, including moving GC/JNI; codec tests alone are not acceptance.
- Builds, macOS runs, Simulator runs and physical-device runs are distinct. Physical-device work is deferred.
- Use a dedicated Simulator and bundle dev.twoyi.artlab, never the neo or comparison App simulator.
- E3 guest JNI bridging and E4 zygote/multi-VM are out of this implementation scope.
- Keep downloaded sources/artifacts, generated DEX, ROM input copies, build products, credentials and logs out of Git.
- Commit independently verified checkpoints; never mark a stage passed with unmet gates. No push or publication.
- Linux owner (user-designated current peer): /sessions/af211fe7-e20c-49c6-a1bc-41d9638c058d, workspace /data/art-apple-e0.
- Linux owns high-heap reference/GC patches; Mac owns Darwin/Apple ABI/build patches. Coordinate overlapping files.

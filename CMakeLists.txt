# SPDX-License-Identifier: Apache-2.0
cmake_minimum_required(VERSION 3.24)
project(art_apple LANGUAGES C CXX ASM)
if(NOT APPLE OR NOT CMAKE_SYSTEM_PROCESSOR MATCHES "arm64|aarch64")
  message(FATAL_ERROR "This recipe is the native Apple arm64 port; Linux E0 has a separate control recipe.")
endif()
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_C_STANDARD 11)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)
set(CMAKE_ARCHIVE_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/lib")
set(CMAKE_LIBRARY_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/lib")
set(CMAKE_RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/bin")
set(AOSP_ROOT "${PROJECT_SOURCE_DIR}/vendor/aosp" CACHE PATH "Verified independent AOSP source closure")
find_package(Python3 3.12 REQUIRED COMPONENTS Interpreter)
include(cmake/Blueprint.cmake)
file(MAKE_DIRECTORY "${CMAKE_BINARY_DIR}/generated")

add_library(art_config INTERFACE)
target_compile_definitions(art_config INTERFACE
  ART_APPLE=1 ART_HEAP_BASE_RELATIVE=1 ART_DEFAULT_GC_TYPE_IS_SS=1
  ART_DEFAULT_COMPACT_DEX_LEVEL=none ART_STATIC_LIBARTBASE=1
  ART_STACK_OVERFLOW_GAP_arm=16384 ART_STACK_OVERFLOW_GAP_arm64=16384
  ART_STACK_OVERFLOW_GAP_x86=16384 ART_STACK_OVERFLOW_GAP_x86_64=16384
  ART_FRAME_SIZE_LIMIT=1736 ART_BASE_ADDRESS=0x70000000
  ART_BASE_ADDRESS_MIN_DELTA=-0x1000000 ART_BASE_ADDRESS_MAX_DELTA=0x1000000
  USE_D8_DESUGAR=1 _LIBCPP_ENABLE_THREAD_SAFETY_ANNOTATIONS)
# Deliberately do not define ART_USE_READ_BARRIER / ART_READ_BARRIER_TYPE_IS_*.
# A macro set to zero still enables several upstream #ifdef paths.
target_compile_options(art_config INTERFACE
  "$<$<COMPILE_LANGUAGE:CXX>:-fno-rtti;-fno-exceptions;-Wno-invalid-offsetof>"
  -fno-omit-frame-pointer)
target_include_directories(art_config INTERFACE
  "${PROJECT_SOURCE_DIR}/src/include" "${CMAKE_BINARY_DIR}/generated"
  "${AOSP_ROOT}/art" "${AOSP_ROOT}/art/runtime" "${AOSP_ROOT}/art/libartbase"
  "${AOSP_ROOT}/art/libdexfile" "${AOSP_ROOT}/art/libdexfile/external/include" "${AOSP_ROOT}/art/libelffile" "${AOSP_ROOT}/art/libprofile"
  "${AOSP_ROOT}/art/libartpalette/include" "${AOSP_ROOT}/art/libnativebridge/include"
  "${AOSP_ROOT}/art/libnativeloader/include" "${AOSP_ROOT}/art/sigchainlib"
  "${AOSP_ROOT}/art/cmdline" "${AOSP_ROOT}/art/tools/cpp-define-generator"
  "${AOSP_ROOT}/libnativehelper/include_jni" "${AOSP_ROOT}/libnativehelper/include"
  "${AOSP_ROOT}/libnativehelper/header_only_include"
  "${AOSP_ROOT}/libnativehelper/include_platform_header_only"
  "${AOSP_ROOT}/system/libbase/include" "${AOSP_ROOT}/system/logging/liblog/include"
  "${AOSP_ROOT}/system/libziparchive/include" "${AOSP_ROOT}/system/core/libcutils/include"
  "${AOSP_ROOT}/system/core/libutils/include" "${AOSP_ROOT}/external/fmtlib/include" "${AOSP_ROOT}/external/lz4/lib"
  "${AOSP_ROOT}/external/cpu_features/include")

include(cmake/Dependencies.cmake)

bp_sources(base_sources art/libartbase libartbase_defaults target.not_windows)
art_enum_source(base_enums art/libartbase art_libartbase_operator_srcs)
add_library(artbase STATIC ${base_sources} ${base_enums})
target_link_libraries(artbase PUBLIC art_config android_base android_log ziparchive artpalette art_z)

bp_sources(dex_sources art/libdexfile libdexfile_defaults target.not_windows)
art_enum_source(dex_enums art/libdexfile dexfile_operator_srcs)
add_library(dexfile STATIC ${dex_sources} ${dex_enums})
target_link_libraries(dexfile PUBLIC artbase)

bp_sources(profile_sources art/libprofile libprofile_defaults)
add_library(artprofile STATIC ${profile_sources})
target_link_libraries(artprofile PUBLIC dexfile)

enable_testing()
add_test(NAME build-tools COMMAND "${Python3_EXECUTABLE}" -m unittest discover
  -s "${PROJECT_SOURCE_DIR}/tests/tooling" -p "test_*.py" -v)

# This validates actual upstream DEX parsing only, never VM execution/E0 acceptance.
add_executable(art-dex-check src/harness/dex_check.cc)
target_link_libraries(art-dex-check PRIVATE dexfile)

execute_process(COMMAND "${Python3_EXECUTABLE}" "${PROJECT_SOURCE_DIR}/tools/build/prepare_elf_headers.py"
  "${AOSP_ROOT}" "${CMAKE_BINARY_DIR}/generated" COMMAND_ERROR_IS_FATAL ANY)

bp_sources(lzma_sources external/lzma/C liblzma)
add_library(art_lzma STATIC ${lzma_sources})
target_compile_definitions(art_lzma PRIVATE _7ZIP_ST)
target_include_directories(art_lzma PUBLIC "${AOSP_ROOT}/external/lzma/C")
bp_sources(elf_sources art/libelffile libelffile-defaults)
add_library(artelf STATIC ${elf_sources})
target_link_libraries(artelf PUBLIC artbase art_lzma)

bp_sources(native_bridge_sources art/libnativebridge libnativebridge)
add_library(nativebridge STATIC ${native_bridge_sources})
target_link_libraries(nativebridge PUBLIC art_config android_log)
bp_sources(native_loader_sources art/libnativeloader libnativeloader)
add_library(nativeloader STATIC ${native_loader_sources})
target_link_libraries(nativeloader PUBLIC art_config android_base nativebridge)

# Generate target-ABI constants by compiling to assembly, not by executing a
# generator built for another architecture. Applicable to Simulator cross-builds.
add_library(art_asm_layout OBJECT "${AOSP_ROOT}/art/tools/cpp-define-generator/asm_defines.cc")
target_link_libraries(art_asm_layout PRIVATE art_config)
target_compile_options(art_asm_layout PRIVATE -S)
add_custom_command(OUTPUT "${CMAKE_BINARY_DIR}/generated/asm_defines.h"
  COMMAND "${Python3_EXECUTABLE}" "${PROJECT_SOURCE_DIR}/tools/build/run_generator.py"
    "${CMAKE_BINARY_DIR}/generated/asm_defines.h" "${Python3_EXECUTABLE}"
    "${AOSP_ROOT}/art/tools/cpp-define-generator/make_header.py" $<TARGET_OBJECTS:art_asm_layout>
  DEPENDS art_asm_layout $<TARGET_OBJECTS:art_asm_layout> VERBATIM COMMAND_EXPAND_LISTS)
add_custom_target(art_asm_header DEPENDS "${CMAKE_BINARY_DIR}/generated/asm_defines.h")

bp_sources(runtime_sources art/runtime libart_defaults target.host arch.arm64)
list(FILTER runtime_sources EXCLUDE REGEX "^:")
# Assembly is added after Mach-O adaptation. This object target exposes C++ port
# errors independently; it is not a complete or runnable VM library.
list(FILTER runtime_sources EXCLUDE REGEX "\\.S$")
art_enum_source(runtime_enums art/runtime art_operator_srcs)
list(FILTER runtime_sources EXCLUDE REGEX "/exec_utils\\.cc$")
list(FILTER runtime_sources EXCLUDE REGEX "/arch/arm64/fault_handler_arm64\\.cc$")
add_library(art_runtime_cpp OBJECT ${runtime_sources} ${runtime_enums}
  src/platform/darwin/exec_utils_darwin.cc src/platform/darwin/fault_handler_arm64_darwin.cc)
add_dependencies(art_runtime_cpp art_asm_header)
target_link_libraries(art_runtime_cpp PRIVATE art_config artprofile artelf nativeloader)
target_include_directories(art_config INTERFACE "${AOSP_ROOT}/external/googletest/googletest/include"
  "${AOSP_ROOT}/external/dlmalloc" "${AOSP_ROOT}/system/unwinding/libbacktrace/include"
  "${AOSP_ROOT}/system/unwinding/libunwindstack/include" "${AOSP_ROOT}/art/odrefresh/include")

add_library(art_apple_platform STATIC src/platform/darwin/futex_darwin.cc)
target_include_directories(art_apple_platform PUBLIC "${PROJECT_SOURCE_DIR}/src/include")
target_link_libraries(art_runtime_cpp PRIVATE art_apple_platform)
add_executable(art-platform-test tests/native/platform_test.cc src/platform/darwin/futex_darwin.cc)
target_compile_definitions(art-platform-test PRIVATE ART_APPLE_FUTEX_TESTING=1)
target_include_directories(art-platform-test PRIVATE "${PROJECT_SOURCE_DIR}/src/include")
add_test(NAME darwin-platform COMMAND art-platform-test)
set_tests_properties(darwin-platform PROPERTIES TIMEOUT 30)

add_executable(art-native-abi-test tests/native/native_call_test.cc tests/native/native_call_arm64.S)
target_include_directories(art-native-abi-test PRIVATE "${PROJECT_SOURCE_DIR}/src/include")
add_test(NAME darwin-native-call-abi COMMAND art-native-abi-test)

# The text streamer expands upstream macros; it does not execute or emit ELF.
set(apple_asm)
foreach(stem quick_entrypoints_arm64 jni_entrypoints_arm64 memcmp16_arm64)
  set(output "${CMAKE_BINARY_DIR}/generated/apple-asm/${stem}.S")
  add_custom_command(OUTPUT "${output}"
    COMMAND "${Python3_EXECUTABLE}" "${PROJECT_SOURCE_DIR}/tools/build/prepare_apple_asm.py"
      --clang "${CMAKE_C_COMPILER}"
      --source "${AOSP_ROOT}/art/runtime/arch/arm64/${stem}.S" --output "${output}"
      --define ART_HEAP_BASE_RELATIVE=1 --define ART_DEFAULT_GC_TYPE_IS_SS=1
      "--define=$<$<NOT:$<CONFIG:Debug>>:NDEBUG>"
      --include "${CMAKE_BINARY_DIR}/generated" --include "${AOSP_ROOT}/art/runtime"
      --include "${AOSP_ROOT}/art/libartbase"
    DEPENDS art_asm_header "${AOSP_ROOT}/art/runtime/arch/arm64/${stem}.S"
      "${AOSP_ROOT}/art/runtime/arch/arm64/asm_support_arm64.S"
      "${AOSP_ROOT}/art/runtime/arch/arm64/asm_support_arm64.h"
      "${CMAKE_BINARY_DIR}/generated/asm_defines.h" tools/build/prepare_apple_asm.py
    VERBATIM)
  list(APPEND apple_asm "${output}")
endforeach()
add_library(art_runtime_asm OBJECT ${apple_asm})
# Archive is a compilation checkpoint, not a linked/runnable runtime.
add_library(art_runtime_archive STATIC $<TARGET_OBJECTS:art_runtime_cpp> $<TARGET_OBJECTS:art_runtime_asm>)

# Strictly linked Mach-O ART library; core JNI/VM execution is still a separate gate.
# Never use -undefined dynamic_lookup to hide missing runtime implementations.
bp_sources(native_helper_sources libnativehelper libnativehelper)
add_library(nativehelper STATIC EXCLUDE_FROM_ALL ${native_helper_sources})
target_link_libraries(nativehelper PUBLIC art_config)
target_include_directories(nativehelper PUBLIC "${AOSP_ROOT}/libnativehelper/include_platform")
add_library(art_lz4 STATIC EXCLUDE_FROM_ALL "${AOSP_ROOT}/external/lz4/lib/lz4.c"
  "${AOSP_ROOT}/external/lz4/lib/lz4hc.c" "${AOSP_ROOT}/external/lz4/lib/lz4frame.c"
  "${AOSP_ROOT}/external/lz4/lib/xxhash.c")
add_library(sigchain STATIC EXCLUDE_FROM_ALL "${AOSP_ROOT}/art/sigchainlib/sigchain.cc")
target_link_libraries(sigchain PUBLIC art_config)
add_library(art_runtime SHARED
  $<TARGET_OBJECTS:art_runtime_cpp> $<TARGET_OBJECTS:art_runtime_asm>)
target_link_libraries(art_runtime PRIVATE art_config artprofile artelf nativeloader
  nativehelper art_apple_platform art_lz4 sigchain)
set_target_properties(art_runtime PROPERTIES OUTPUT_NAME art)
add_library(art_backtrace_map STATIC EXCLUDE_FROM_ALL
  "${AOSP_ROOT}/system/unwinding/libbacktrace/BacktraceMap.cpp")
target_link_libraries(art_backtrace_map PUBLIC art_config android_base)
target_sources(art_runtime PRIVATE src/platform/darwin/odr_statslog_darwin.cc)
target_link_libraries(art_runtime PRIVATE art_backtrace_map)
add_executable(art-darwin-services-test tests/native/darwin_services_test.cc)
target_link_libraries(art-darwin-services-test PRIVATE artpalette sigchain art_backtrace_map)
add_test(NAME darwin-services COMMAND art-darwin-services-test)
set_tests_properties(darwin-services PROPERTIES TIMEOUT 15)
add_executable(art-load-test tests/native/load_art_test.cc)
target_include_directories(art-load-test PRIVATE "${AOSP_ROOT}/libnativehelper/include_jni")
add_dependencies(art-load-test art_runtime)
add_test(NAME darwin-art-load COMMAND art-load-test $<TARGET_FILE:art_runtime>)
add_executable(art-heap-window-test tests/native/heap_window_test.cc)
target_link_libraries(art-heap-window-test PRIVATE artbase)
add_test(NAME darwin-heap-window COMMAND art-heap-window-test)
set_tests_properties(darwin-heap-window PROPERTIES TIMEOUT 15)
# This harness really creates a VM and runs the shared probe. CoreNative.cmake
# registers the actual E1 gate separately from the host-only checks.
add_executable(art-vm-probe src/harness/art_vm_probe.cc)
target_include_directories(art-vm-probe PRIVATE "${AOSP_ROOT}/libnativehelper/include_jni")
target_link_libraries(art-vm-probe PRIVATE art_runtime)
add_library(e0probe SHARED tests/shared/E0Probe.cc)
target_link_libraries(e0probe PRIVATE art_config art_runtime)

include(cmake/CoreNative.cmake)

if(CMAKE_SYSTEM_NAME STREQUAL "iOS")
  if(NOT CMAKE_OSX_SYSROOT MATCHES "[sS]imulator")
    message(FATAL_ERROR "Physical-device work is deferred; use the arm64 Simulator SDK.")
  endif()
  enable_language(OBJCXX)
  add_executable(artlab MACOSX_BUNDLE app/simulator/main.mm src/harness/art_vm_probe.cc)
  target_compile_definitions(artlab PRIVATE ART_APPLE_EMBEDDED=1)
  target_compile_options(artlab PRIVATE "$<$<COMPILE_LANGUAGE:OBJCXX>:-fobjc-arc>")
  target_include_directories(artlab PRIVATE "${AOSP_ROOT}/libnativehelper/include_jni")
  target_link_libraries(artlab PRIVATE art_runtime "-framework UIKit" "-framework Foundation" "-framework CoreGraphics")
  set_target_properties(artlab PROPERTIES OUTPUT_NAME ArtLab
    MACOSX_BUNDLE_INFO_PLIST "${PROJECT_SOURCE_DIR}/app/simulator/Info.plist"
    BUILD_WITH_INSTALL_RPATH TRUE INSTALL_RPATH "@executable_path/Frameworks")
endif()

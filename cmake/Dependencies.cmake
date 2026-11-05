# SPDX-License-Identifier: Apache-2.0
foreach(required system/libbase/Android.bp system/logging/liblog/Android.bp
    system/libziparchive/Android.bp libnativehelper/include_jni/jni.h)
  if(NOT EXISTS "${AOSP_ROOT}/${required}")
    message(FATAL_ERROR "Pinned dependency input missing: ${required}. Import the peer dependency package first.")
  endif()
endforeach()

bp_sources(log_sources system/logging/liblog liblog target.not_windows)
add_library(android_log STATIC ${log_sources})
target_link_libraries(android_log PUBLIC art_config)
target_compile_definitions(android_log PRIVATE LIBLOG_LOG_TAG=1006 SNET_EVENT_LOG_TAG=1397638484 ANDROID_DEBUGGABLE=0)

add_library(fmtlib STATIC "${AOSP_ROOT}/external/fmtlib/src/format.cc" "${AOSP_ROOT}/external/fmtlib/src/os.cc")
target_include_directories(fmtlib PUBLIC "${AOSP_ROOT}/external/fmtlib/include")

bp_sources(android_base_sources system/libbase libbase_defaults target.darwin)
add_library(android_base STATIC ${android_base_sources})
target_link_libraries(android_base PUBLIC art_config android_log fmtlib)
target_compile_definitions(android_base PRIVATE _FILE_OFFSET_BITS=64)

bp_sources(zip_sources system/libziparchive libziparchive_defaults)
add_library(ziparchive STATIC ${zip_sources})
set_property(TARGET ziparchive PROPERTY CXX_STANDARD 20)
target_include_directories(ziparchive PUBLIC "${AOSP_ROOT}/system/libziparchive/incfs_support/include"
  "${AOSP_ROOT}/external/googletest/googletest/include")
target_compile_definitions(ziparchive PRIVATE ZLIB_CONST INCFS_SUPPORT_DISABLED=1 _FILE_OFFSET_BITS=64)
target_link_libraries(ziparchive PUBLIC art_config android_base android_log art_z)

# Native Mach scheduling; unsupported optional Android services report it.
add_library(artpalette STATIC "${PROJECT_SOURCE_DIR}/src/platform/darwin/palette_darwin.cc")
target_include_directories(artpalette PRIVATE "${AOSP_ROOT}/art/libartpalette/system")
target_link_libraries(artpalette PUBLIC art_config android_base)

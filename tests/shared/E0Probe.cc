#include <jni.h>
#include <cinttypes>
#include <cstdio>
#include <thread>
#include "gc/heap.h"
#include "instrumentation.h"
#include "mirror/object-inl.h"
#include "runtime.h"
#include "scoped_thread_state_change-inl.h"
#ifdef ART_HEAP_BASE_RELATIVE
#include "base/heap_reference.h"
#endif

namespace {
void Require(JNIEnv* env, bool value, const char* message) {
  if (!value) env->FatalError(message);
}
uintptr_t Address(JNIEnv* env, jobject value) {
  art::ScopedObjectAccess soa(env);
  return reinterpret_cast<uintptr_t>(soa.Decode<art::mirror::Object>(value).Ptr());
}
jclass Probe(JNIEnv* env) { return env->FindClass("E0Probe"); }
void JavaGc(JNIEnv* env) {
  jclass probe = Probe(env);
  jmethodID method = env->GetStaticMethodID(probe, "forceGc", "()V");
  env->CallStaticVoidMethod(probe, method);
  Require(env, !env->ExceptionCheck(), "GC callback threw");
  env->DeleteLocalRef(probe);
}
}
extern "C" JNIEXPORT jlong JNICALL Java_E0Probe_configuration(JNIEnv* env, jclass, jboolean high) {
  art::Runtime* runtime = art::Runtime::Current();
  Require(env, runtime != nullptr && !runtime->UseJitCompilation() && runtime->GetJit() == nullptr,
          "JIT present in E0");
  Require(env, runtime->GetInstrumentation()->IsForcedInterpretOnly(), "-Xint missing");
  Require(env, !runtime->GetHeap()->HasBootImageSpace(), "boot image present");
  Require(env, runtime->GetHeap()->CurrentCollectorType() == art::gc::kCollectorTypeSS,
          "SS collector missing");
#ifdef ART_USE_READ_BARRIER
  env->FatalError("read barrier macro must be absent");
#endif
#ifdef ART_HEAP_BASE_RELATIVE
  Require(env, high && art::HeapReferenceBase() > UINT32_MAX, "high heap contract missing");
  std::printf("E0_CONFIG image_less=true jit=false xint=true gc=SS read_barrier=false base=%#" PRIxPTR "\n",
              art::HeapReferenceBase());
  return art::HeapReferenceBase();
#else
  Require(env, !high, "stock runtime cannot validate E0 high heap");
  std::puts("E0_CONFIG image_less=true jit=false xint=true gc=SS read_barrier=false base=0");
  return 0;
#endif
}
extern "C" JNIEXPORT jlong JNICALL Java_E0Probe_address(JNIEnv* env, jclass, jobject value) {
  return Address(env, value);
}
extern "C" JNIEXPORT jobject JNICALL Java_E0Probe_identity(JNIEnv*, jclass, jobject value) {
  return value;
}
extern "C" JNIEXPORT jobject JNICALL Java_E0Probe_mixed(
    JNIEnv* env, jclass, jobject value, jint i, jlong j, jfloat f, jdouble d, jobject tail) {
  Require(env, i == -19 && j == 0x123456789abcdefLL && art::bit_cast<uint32_t>(f) == 0x3fa00000u &&
          art::bit_cast<uint64_t>(d) == 0xc023000000000000ULL &&
          env->IsSameObject(value, tail), "generic JNI argument corruption");
  return env->NewLocalRef(value);
}
extern "C" JNIEXPORT void JNICALL Java_E0Probe_referencesAndCallbacks(JNIEnv* env, jclass, jobject node) {
  jobject global = env->NewGlobalRef(node);
  jweak weak = env->NewWeakGlobalRef(node);
  Require(env, env->PushLocalFrame(16) == JNI_OK, "PushLocalFrame failed");
  jobject local = env->NewLocalRef(node);
  uintptr_t before = Address(env, node);
  uint64_t gc_before = art::Runtime::Current()->GetHeap()->GetGcCount();
  JavaGc(env);
  uintptr_t after = Address(env, node);
  uint64_t gc_after = art::Runtime::Current()->GetHeap()->GetGcCount();
  std::printf("E0_GC_OBSERVATION before=%#" PRIxPTR " after=%#" PRIxPTR " count=%" PRIu64 "->%" PRIu64 "\n",
              before, after, gc_before, gc_after);
  std::fflush(stdout);
  Require(env, gc_after > gc_before && before != after, "real moving GC not observed");
  Require(env, env->IsSameObject(global, local) && env->IsSameObject(weak, local) &&
          Address(env, global) == after && Address(env, weak) == after,
          "JNI references failed to follow moving GC");
  jclass probe = Probe(env);
  jmethodID callback = env->GetStaticMethodID(probe, "callback", "(Ljava/lang/Object;I)Ljava/lang/Object;");
  jobject result = env->CallStaticObjectMethod(probe, callback, global, 5);
  Require(env, !env->ExceptionCheck() && env->IsSameObject(result, node), "bidirectional JNI callback");
  jobject escaped = env->PopLocalFrame(result);
  Require(env, env->IsSameObject(escaped, node), "PopLocalFrame result");
  env->DeleteLocalRef(escaped);
  env->DeleteWeakGlobalRef(weak);
  env->DeleteGlobalRef(global);
  std::printf("E0_MOVING_GC before=%#" PRIxPTR " after=%#" PRIxPTR " count=%" PRIu64 "->%" PRIu64 "\n",
              before, after, gc_before, gc_after);
}
extern "C" JNIEXPORT void JNICALL Java_E0Probe_attachedThread(JNIEnv* env, jclass, jobject node) {
  JavaVM* vm = nullptr;
  Require(env, env->GetJavaVM(&vm) == JNI_OK, "GetJavaVM failed");
  jobject global = env->NewGlobalRef(node);
  jclass probe = static_cast<jclass>(env->NewGlobalRef(Probe(env)));
  jmethodID callback = env->GetStaticMethodID(probe, "callback", "(Ljava/lang/Object;I)Ljava/lang/Object;");
  bool okay = false;
  std::thread thread([&] {
    JNIEnv* attached = nullptr;
    if (vm->AttachCurrentThread(&attached, nullptr) != JNI_OK) return;
    jobject result = attached->CallStaticObjectMethod(probe, callback, global, 7);
    okay = !attached->ExceptionCheck() && attached->IsSameObject(result, global);
    if (vm->DetachCurrentThread() != JNI_OK) okay = false;
  });
  thread.join();
  Require(env, okay, "attached native thread callback failed");
  env->DeleteGlobalRef(global);
  env->DeleteGlobalRef(probe);
}
extern "C" JNIEXPORT void JNICALL Java_E0Probe_throwFromNative(JNIEnv* env, jclass, jobject node) {
  Require(env, node != nullptr, "exception argument lost");
  env->ThrowNew(env->FindClass("java/lang/IllegalStateException"), "E0 native exception");
}
extern "C" JNIEXPORT void JNICALL Java_E0Probe_weakCollection(JNIEnv* env, jclass) {
  jclass object = env->FindClass("java/lang/Object");
  jobject temp = env->NewObject(object, env->GetMethodID(object, "<init>", "()V"));
  jweak weak = env->NewWeakGlobalRef(temp);
  env->DeleteLocalRef(temp);
  JavaGc(env);
  Require(env, env->IsSameObject(weak, nullptr), "unreachable weak JNI reference not cleared");
  env->DeleteWeakGlobalRef(weak);
  env->DeleteLocalRef(object);
}

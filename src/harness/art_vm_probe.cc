// SPDX-License-Identifier: Apache-2.0
#include "jni.h"
#include <cstdio>
#include <string>
#include <vector>
#if defined(ART_APPLE_EMBEDDED)
extern void ArtAppleProbeBeforeDestroy();
int ArtAppleRunProbe(int argc,char**argv) {
#else
int main(int argc,char**argv) {
#endif
  if(argc<2) { std::fprintf(stderr,"usage: art-vm-probe VM_OPTION...\n"); return 2; }
  std::vector<JavaVMOption> options;
  for(int i=1;i<argc;++i) options.push_back({argv[i],nullptr});
  JavaVMInitArgs args{}; args.version=JNI_VERSION_1_6; args.ignoreUnrecognized=JNI_FALSE;
  args.nOptions=static_cast<jint>(options.size()); args.options=options.data();
  JavaVM* vm=nullptr; JNIEnv* env=nullptr;
  std::puts("ART_APPLE_VM_CREATE_BEGIN"); std::fflush(stdout);
  jint result=JNI_CreateJavaVM(&vm,&env,&args);
  if(result!=JNI_OK || !vm || !env) { std::fprintf(stderr,"ART_APPLE_VM_CREATE_FAIL code=%d\n",result); return 1; }
  std::puts("ART_APPLE_VM_CREATE_OK");
  jclass probe=env->FindClass("E0Probe");
  jclass string=env->FindClass("java/lang/String");
  jmethodID main_method=probe ? env->GetStaticMethodID(probe,"main","([Ljava/lang/String;)V") : nullptr;
  if(!probe || !string || !main_method || env->ExceptionCheck()) {
    env->ExceptionDescribe(); vm->DestroyJavaVM(); return 1;
  }
  jstring high=env->NewStringUTF("high");
  jobjectArray arguments=env->NewObjectArray(1,string,high);
  env->CallStaticVoidMethod(probe,main_method,arguments);
  bool failed=env->ExceptionCheck(); if(failed) env->ExceptionDescribe();
  env->DeleteLocalRef(arguments);env->DeleteLocalRef(high);env->DeleteLocalRef(string);env->DeleteLocalRef(probe);
#if defined(ART_APPLE_EMBEDDED)
  ArtAppleProbeBeforeDestroy();
#endif
  jint destroyed=vm->DestroyJavaVM();
  if(failed || destroyed!=JNI_OK) return 1;
#if defined(ART_APPLE_EMBEDDED)
  std::puts("ART_APPLE_PROBE_EMBEDDED_PASS");
#else
  std::puts("ART_APPLE_PROBE_PROCESS_PASS");
#endif
  return 0;
}

// SPDX-License-Identifier: Apache-2.0
#include "palette/palette.h"
#include "sigchain.h"
#include "backtrace/BacktraceMap.h"
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <pthread.h>
#include <unistd.h>
#include <signal.h>
#define REQUIRE(x) do { if (!(x)) { std::fprintf(stderr,"DARWIN_SERVICE_FAIL line=%d %s errno=%d\n",__LINE__,#x,errno); std::abort(); } } while(false)
static volatile sig_atomic_t special=0, user=0, consume=0;
static bool Special(int sig, siginfo_t*, void*) { if(sig==SIGUSR1) ++special; return consume != 0; }
static void User(int sig) { if(sig==SIGUSR1) ++user; }
int main() {
  uint64_t tid; REQUIRE(pthread_threadid_np(nullptr,&tid)==0); REQUIRE(tid<=INT32_MAX);
  int initial=0, current=0;
  REQUIRE(PaletteSchedGetPriority(tid,&initial)==PALETTE_STATUS_OK);
  REQUIRE(PaletteSchedSetPriority(tid,3)==PALETTE_STATUS_OK);
  REQUIRE(PaletteSchedGetPriority(tid,&current)==PALETTE_STATUS_OK && current==3);
  REQUIRE(PaletteSchedSetPriority(tid,initial)==PALETTE_STATUS_OK);
  REQUIRE(PaletteSchedSetPriority(tid,0)==PALETTE_STATUS_INVALID_ARGUMENT);
  bool enabled=true; REQUIRE(PaletteTraceEnabled(&enabled)==PALETTE_STATUS_OK && !enabled);
  REQUIRE(PaletteTraceBegin("unsupported-test")==PALETTE_STATUS_NOT_SUPPORTED);
  std::puts("HOST_PLATFORM_PASS real_mach_thread_priority execution_test=false");
  struct sigaction previous{}, action{}; sigemptyset(&action.sa_mask); action.sa_handler=User;
  REQUIRE(sigaction(SIGUSR1,&action,&previous)==0);
  art::SigchainAction special_action{Special,{},0}; sigemptyset(&special_action.sc_mask);
  art::AddSpecialSignalHandlerFn(SIGUSR1,&special_action);
  REQUIRE(raise(SIGUSR1)==0); REQUIRE(special==1 && user==1);
  consume=1; REQUIRE(raise(SIGUSR1)==0); REQUIRE(special==2 && user==1);
  art::RemoveSpecialSignalHandlerFn(SIGUSR1,Special);
  REQUIRE(raise(SIGUSR1)==0); REQUIRE(special==2 && user==2);
  REQUIRE(sigaction(SIGUSR1,&previous,nullptr)==0);
  std::puts("HOST_PLATFORM_PASS actual_signal_chain execution_test=false");
  std::unique_ptr<BacktraceMap> map(BacktraceMap::Create(getpid())); REQUIRE(map!=nullptr);
  backtrace_map_t found; map->FillIn(reinterpret_cast<uintptr_t>(main),&found);
  REQUIRE(found.start<=reinterpret_cast<uintptr_t>(main) && found.end>reinterpret_cast<uintptr_t>(main));
  REQUIRE((found.flags & PROT_EXEC)!=0);
  std::puts("HOST_PLATFORM_PASS mach_vm_map_contains_code execution_test=false");
}

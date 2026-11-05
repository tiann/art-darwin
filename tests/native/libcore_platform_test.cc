// SPDX-License-Identifier: Apache-2.0
#include "art_apple/libcore_darwin.h"
#include "base/time_utils.h"
#include <cstdio>
#include <cstdlib>
#include <time.h>
#define REQUIRE(x) do { if (!(x)) { std::fprintf(stderr,"CORE_PLATFORM_FAIL line=%d %s errno=%d\n",__LINE__,#x,errno); std::abort(); } } while(false)
static uint64_t Ns(const timespec& t) { return uint64_t(t.tv_sec)*1000000000ULL+t.tv_nsec; }
int main() {
  timespec native{}, deadline{};
  REQUIRE(clock_gettime(CLOCK_MONOTONIC,&native)==0);
  uint64_t now=art::NanoTime();
  REQUIRE(now>=Ns(native) && now-Ns(native)<1000000000ULL);
  art::InitTimeSpec(true,CLOCK_MONOTONIC,0,0,&deadline);
  REQUIRE(Ns(deadline)>=now && Ns(deadline)-now<1000000000ULL);
  uint64_t cpu=art::ThreadCpuNanoTime(), process=art::ProcessCpuNanoTime();
  REQUIRE(cpu!=UINT64_MAX && process!=UINT64_MAX && cpu>0 && process>0);
  volatile uint64_t sum=0;
  for(uint64_t i=0;i<1000000;++i) sum+=i;
  REQUIRE(sum==499999500000ULL && art::ThreadCpuNanoTime()>cpu && art::ProcessCpuNanoTime()>process);
  int fds[2];
  REQUIRE(art_apple_pipe2(fds,-1)==-1 && errno==EINVAL);
  REQUIRE(art_apple_pipe2(fds,O_CLOEXEC|O_NONBLOCK)==0);
  for(int fd:fds) { REQUIRE(fcntl(fd,F_GETFD)&FD_CLOEXEC); REQUIRE(fcntl(fd,F_GETFL)&O_NONBLOCK); }
  char byte='z'; REQUIRE(read(fds[0],&byte,1)==-1 && errno==EAGAIN);
  REQUIRE(write(fds[1],&byte,1)==1); byte=0; REQUIRE(read(fds[0],&byte,1)==1 && byte=='z');
  close(fds[0]); close(fds[1]);
  std::puts("LIBCORE_PLATFORM_PASS actual_monotonic_cpu_clocks_and_pipe execution_test=false");
}

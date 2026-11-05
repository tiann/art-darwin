// SPDX-License-Identifier: Apache-2.0
#include <cstdio>
#include <memory>
#include <string>
#include <vector>
#include "base/logging.h"
#include "base/mem_map.h"
#include "dex/art_dex_file_loader.h"
#include "dex/dex_file.h"

int main(int argc, char** argv) {
  if (argc < 2) { std::fprintf(stderr, "usage: art-dex-check JAR_OR_DEX...\n"); return 2; }
  art::InitLogging(argv, android::base::DefaultAborter);
  art::MemMap::Init();
  art::ArtDexFileLoader loader;
  size_t total = 0;
  for (int i = 1; i < argc; ++i) {
    std::vector<std::unique_ptr<const art::DexFile>> dex;
    std::string error;
    if (!loader.Open(argv[i], argv[i], true, true, &error, &dex)) {
      std::fprintf(stderr, "DEX_VERIFY_FAIL file=%s reason=%s\n", argv[i], error.c_str());
      return 1;
    }
    for (const auto& file : dex) {
      std::printf("DEX_VERIFY_OK location=%s bytes=%zu classes=%u\n", file->GetLocation().c_str(), file->Size(), file->NumClassDefs());
      ++total;
    }
  }
  std::printf("DEX_VERIFY_COMPLETE files=%zu execution_test=false\n", total);
  art::MemMap::Shutdown();
  return 0;
}

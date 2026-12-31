// Check the actual guest modules before transferring them to an iOS build.
// This is a host-only test, never a runtime shader pass.
#include "gpu/shaders/shader_cache.h"
#include <smolv.h>
#include <spirv.hpp>
#include <zstd.h>

#include <cstdio>
#include <span>
#include <vector>

namespace {
const char *CheckModule(std::span<const uint8_t> cache, const ShaderCacheEntry &entry) {
  if (entry.spirvOffset > cache.size() || !entry.spirvSize ||
      entry.spirvSize > cache.size() - entry.spirvOffset)
    return "invalid cache range";
  const auto data = cache.subspan(entry.spirvOffset, entry.spirvSize);
  const size_t bytes = smolv::GetDecodedBufferSize(data.data(), data.size());
  if (bytes <= 5 * sizeof(uint32_t) || bytes % sizeof(uint32_t))
    return "invalid module size";
  std::vector<uint32_t> words(bytes / sizeof(uint32_t));
  if (!smolv::Decode(data.data(), data.size(), words.data(), bytes) ||
      words[0] != spv::MagicNumber)
    return "cannot decode SPIR-V";

  // Skip the five header words. Test instruction opcodes, not operands:
  // e.g. the value 90 can also be a perfectly valid result ID.
  for (size_t i = 5; i < words.size();) {
    const size_t count = words[i] >> spv::WordCountShift;
    if (!count || count > words.size() - i)
      return "truncated SPIR-V instruction";
    switch (words[i] & spv::OpCodeMask) {
    case spv::OpImageSampleDrefImplicitLod:
    case spv::OpImageSampleDrefExplicitLod:
    case spv::OpImageSampleProjDrefImplicitLod:
    case spv::OpImageSampleProjDrefExplicitLod:
    case spv::OpImageDrefGather:
      return "Dref would turn the shared color heap into a depth array on MoltenVK 1.4.2";
    }
    i += count;
  }
  return nullptr;
}
} // namespace

int main() {
  std::vector<uint8_t> cache(g_spirvCacheDecompressedSize);
  if (!g_shaderCacheEntryCount || cache.empty() ||
      ZSTD_decompress(cache.data(), cache.size(), g_compressedSpirvCache,
                      g_spirvCacheCompressedSize) != cache.size()) {
    std::fprintf(stderr, "Empty or unreadable iOS shader cache\n");
    return 1;
  }
  for (size_t i = 0; i < g_shaderCacheEntryCount; ++i) {
    const auto &entry = g_shaderCacheEntries[i];
    if (const char *error = CheckModule(cache, entry)) {
      std::fprintf(stderr, "iOS shader %016llX: %s\n",
                   static_cast<unsigned long long>(entry.hash), error);
      return 1;
    }
  }
  std::printf("Verified %zu iOS shaders: no depth comparison instructions\n",
              g_shaderCacheEntryCount);
}

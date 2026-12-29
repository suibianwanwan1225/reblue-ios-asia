// Exercise the linked kernel without loading a title or allocating a full physical image.
#include <rex/kernel/heap.h>
#include <rex/ppc/mmio.h>

#include <cstdio>
#include <string_view>

namespace {
using rex::kernel::GuestAddressSpace;
using rex::memory::PageAccess;

#define CHECK(condition)                                                    \
  do {                                                                      \
    if (!(condition)) {                                                     \
      std::fprintf(stderr, "line %d: %s failed\n", __LINE__, #condition);   \
      return false;                                                         \
    }                                                                       \
  } while (false)

bool Initialize(GuestAddressSpace &space) {
  CHECK(space.Initialize());
  CHECK(space.GetVirtualMembase());
  CHECK(space.GetPhysicalMembase() == space.GetVirtualMembase() + 0x100000000ull);
#if defined(__APPLE__)
  static_assert(rex::memory::detail::kPhysicalOffsetInCode);
  CHECK(rex::memory::GetPageSize() == 0x4000);
  CHECK(space.GetFileName().empty());
#endif
  return true;
}

bool CheckAliases() {
  GuestAddressSpace space;
  CHECK(Initialize(space));
  // Volatile forces each read to observe the other mapping, including in Release.
  auto *image = space.TranslateVirtual<volatile u8 *>(0x8000001c);
  auto *mirror = space.TranslateVirtual<volatile u8 *>(0x9000001c);
  CHECK(*image == 0x2a && *mirror == *image);
  *mirror = 0x6d;
  CHECK(*image == 0x6d);

  // Both sides of a 16 KiB boundary, and the last byte before the MMIO blocks.
  for (u32 offset : {0x1000u, 0x3fffu, 0x4000u, 0x10001u, 0xc7ffffu}) {
    auto *raw = space.TranslatePhysical<volatile u8 *>(offset);
    auto *writeback = space.TranslateVirtual<volatile u8 *>(0x7f000000 + offset);
    *writeback = 0x74;
    CHECK(*raw == 0x74);
    for (u32 guest : {0xa0000000 + offset, 0xc0000000 + offset, 0xe0000000 + offset - 0x1000}) {
      CHECK(space.GetPhysicalAddress(guest) == offset);
      CHECK(space.HostToGuestVirtual(space.TranslateVirtual(guest)) == guest);
      auto *view = space.TranslateVirtual<volatile u8 *>(guest);
      *raw = 0x35;
      CHECK(*view == 0x35);
      *view = 0xb9;
      CHECK(*raw == 0xb9 && *writeback == 0xb9);
    }
  }
  return true;
}

bool CheckProtection() {
  GuestAddressSpace space;
  CHECK(Initialize(space));
  for (auto block : {rex::ppc::MMIOBlock::kGPU, rex::ppc::MMIOBlock::kAPU}) {
    const auto address = rex::ppc::MMIOBlockBase(block);
    size_t length = 0;
    PageAccess access{};
    CHECK(rex::memory::QueryProtect(space.TranslateVirtual(address), length, access));
    CHECK(access == PageAccess::kNoAccess && length >= rex::ppc::kMMIOBlockSize);
    CHECK(rex::memory::QueryProtect(space.TranslatePhysical(address - 0x7f000000), length, access));
    CHECK(access == PageAccess::kReadWrite);
  }

  // Releasing one 4 KiB guest page must leave its neighbor writable on a 16 KiB host.
  constexpr u32 first = 0x10000000, second = first + 0x1000;
  auto *heap = space.LookupHeap(first);
  CHECK(heap);
  for (u32 address : {first, second}) {
    CHECK(heap->AllocFixed(address, 0x1000, 0x1000,
                           rex::kernel::kMemoryAllocationReserve | rex::kernel::kMemoryAllocationCommit,
                           rex::kernel::kMemoryProtectRead | rex::kernel::kMemoryProtectWrite));
  }
  auto *neighbor = space.TranslateVirtual<volatile u8 *>(second);
  *neighbor = 0x47;
  CHECK(heap->Release(first));
  CHECK(!space.TryTranslateVirtual(first));
  CHECK(space.TryTranslateVirtual(second, rex::kernel::kMemoryProtectWrite));
  CHECK(*neighbor == 0x47);
  *neighbor = 0x55;
  CHECK(heap->Release(second));
  return true;
}

bool CheckRelease() {
  for (int pass = 0; pass < 2; ++pass) {
    uintptr_t base;
    {
      GuestAddressSpace space;
      CHECK(Initialize(space));
      base = reinterpret_cast<uintptr_t>(space.GetVirtualMembase());
      CHECK(*space.TranslatePhysical(0x8000) == 0);
      *space.TranslatePhysical(0x8000) = 0xf1;
    }
    // Inspect every view after the destructor runs, including both ends of the reservation.
    for (auto offset : {0ull, 0x40000000ull, 0x7f000000ull, 0x80000000ull, 0x90000000ull,
                        0xa0000000ull, 0xc0000000ull, 0xe0000000ull, 0x100000000ull, 0x11fffffffull}) {
      size_t length = 0;
      PageAccess access{};
      CHECK(!rex::memory::QueryProtect(reinterpret_cast<void *>(base + offset), length, access));
    }
  }
  return true;
}
} // namespace

int main(int argc, char **argv) {
  if (argc != 2)
    return 2;
  const std::string_view which = argv[1];
  if (which == "aliases")
    return CheckAliases() ? 0 : 1;
  if (which == "protection")
    return CheckProtection() ? 0 : 1;
  if (which == "release")
    return CheckRelease() ? 0 : 1;
  return 2;
}

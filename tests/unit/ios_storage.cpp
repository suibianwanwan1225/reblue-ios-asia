#include "platform/ios_documents.h"

#include <fstream>
#include <iostream>
#include <string_view>

namespace fs = std::filesystem;
using namespace bd::platform::ios;

// Run in CTest's build directory; never write to a real game or profile.
bool Run(std::string_view test, const fs::path &docs) {
  const auto game = docs / "game";
  if (test == "writable") {
    if (!PrepareStorage(docs).empty() || fs::exists(game))
      return false;
    const auto save = docs / "profiles/default/saves/slot";
    std::ofstream(save) << "existing";
    return PrepareStorage(docs).empty() && fs::file_size(save) == 8 &&
           fs::is_directory(docs / "cache") && fs::is_directory(docs / "logs");
  }
  if (test == "blocked") {
    std::ofstream(docs / "profiles") << "occupied";
    return !PrepareStorage(docs).empty() && !PrepareStorage({}).empty();
  }
  if (test == "logs_unavailable") {
    std::ofstream(docs / "logs") << "occupied";
    if (!PrepareStorage(docs).empty())
      return false;
    const auto save = docs / "profiles/default/saves/slot";
    std::ofstream(save) << "existing";
    return PrepareStorage(docs).empty() && fs::file_size(save) == 8 &&
           fs::is_regular_file(docs / "logs") && fs::file_size(docs / "logs") == 8;
  }
  if (test == "missing")
    return CheckGame(game, true).find("重新安裝") != std::string::npos &&
           CheckGame(game, false).find("我的 iPhone") != std::string::npos;

  fs::create_directories(game / "pack");
  for (auto *name : {"default.xex", "bd_boot.ini", "pack/!necessity.ipk"})
    std::ofstream(game / name) << "fixture";
  const auto tw = game / "pack/packmem_tw.ipk";
  if (test == "incomplete") {
    if (CheckGame(game, false).find("packmem_tw.ipk") == std::string::npos)
      return false;
    std::ofstream(tw).close();
    return !CheckGame(game, true).empty() && fs::file_size(tw) == 0;
  }
  std::ofstream(tw) << "fixture";
  return test == "complete" && CheckGame(game, true).empty() &&
         CheckGame(game, false).empty();
}

int main(int argc, char **argv) {
  if (argc != 2)
    return 2;
  const auto docs = fs::current_path() / ("storage-" + std::string(argv[1]));
  if (!fs::create_directory(docs))
    return 2;
  const bool passed = Run(argv[1], docs);
  fs::remove_all(docs);
  if (!passed)
    std::cerr << "Storage scenario failed: " << argv[1] << '\n';
  return passed ? 0 : 1;
}

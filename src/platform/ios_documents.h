#pragma once

#include <filesystem>
#include <string>
#include <string_view>
#include <system_error>

namespace bd::platform::ios {

// Resolve on each launch: the container path can change after an app update.
std::filesystem::path DocumentsDirectory();
std::filesystem::path BundleDirectory();
std::filesystem::path TemporaryDirectory();
void ExcludeGameDataFromBackup(const std::filesystem::path &documents);

// Kept independent of Foundation so the same checks run on a desktop staging
// tree. Never create game/: importing a folder in Files must not nest it.
inline std::string PrepareStorage(const std::filesystem::path &documents) {
  if (!documents.is_absolute())
    return "無法取得應用程式的文件目錄。";
  for (const char *dir : {"logs", "cache", "profiles/default/saves"}) {
    std::error_code ec;
    std::filesystem::create_directories(documents / dir, ec);
    // An unavailable log folder disables diagnostics, not the game.
    if (ec && std::string_view(dir) != "logs")
      return std::string("無法建立資料夾，請檢查可用空間：") + dir;
  }
  return {};
}

// This checks startup prerequisites, not the integrity of every game file.
inline std::string CheckGame(const std::filesystem::path &game, bool bundled) {
  std::error_code ec;
  const std::string hint = bundled
      ? "請重新安裝含有完整遊戲資料的版本。"
      : "請在「檔案」中開啟「我的 iPhone」→「re:Blue」，"
        "放入完整的 game 資料夾後重新開啟應用程式。";
  if (!game.is_absolute() || !std::filesystem::is_directory(game, ec))
    return hint;
  for (const char *name : {"default.xex", "bd_boot.ini", "pack/!necessity.ipk",
                           "pack/packmem_tw.ipk"}) {
    const auto file = game / name;
    if (!std::filesystem::is_regular_file(file, ec) ||
        std::filesystem::file_size(file, ec) == 0 || ec)
      return std::string("缺少檔案或無法讀取：game/") + name +
             "。" + hint;
  }
  return {};
}

} // namespace bd::platform::ios

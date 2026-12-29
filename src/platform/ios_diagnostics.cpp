#include "platform/ios_diagnostics.h"

#include <array>
#include <string>
#include <system_error>

#include <rex/logging/logger.h>
#include <rex/string/text.h>

namespace bd::platform::ios {
namespace fs = std::filesystem;
namespace {

// Never follow a link or delete anything except our exact output names.
bool PrepareLogFiles(const fs::path &dir, bool clear) {
  std::error_code ec;
  if (!dir.is_absolute() || !fs::is_directory(fs::symlink_status(dir, ec)))
    return false;
  std::array<fs::path, kLogParts> existing;
  for (int i = 0; i < kLogParts; ++i) {
    const auto file = dir / (i ? "reblue." + std::to_string(i) + ".log"
                              : "reblue.log");
    const auto status = fs::symlink_status(file, ec);
    if (status.type() == fs::file_type::not_found)
      continue;
    if (ec || !fs::is_regular_file(status) || fs::hard_link_count(file, ec) != 1)
      return false;
    existing[i] = file;
  }
  // Validate the entire set before removing even the newest log.
  if (clear) {
    for (const auto &file : existing)
      if (!file.empty() && !fs::remove(file, ec))
        return false;
  }
  return true;
}
} // namespace

rex::Result<void> ConfigureDiagnostics(const fs::path &documents,
                                       LogPreferences prefs) {
  auto &logger = rex::GetLogger();
  const auto folder = documents / "logs";
  const bool enabled = prefs.mode != LogPreferences::Mode::Off;
  const bool ready =
      (!enabled && !prefs.clear) || PrepareLogFiles(folder, prefs.clear);
  // An imported desktop profile must not redirect the log or remove its limit.
  // The SDK still handles startup replay, periodic flush and crash reporting.
  REX_TRY_VOID(logger.file.Lock(enabled && ready));
  REX_TRY_VOID(logger.console.Lock(false));
  REX_TRY_VOID(logger.debugger.Lock(false));
  const bool detailed = prefs.mode == LogPreferences::Mode::Detailed;
  REX_TRY_VOID(logger.level.Lock(!enabled ? "off" : detailed ? "debug" : "info"));
  if (!ready)
    return rex::Err<void>(rex::ErrorCategory::kIO, "無法使用日誌資料夾。");
  if (enabled) {
    REX_TRY_VOID(logger.file_name.Lock(rex::string::PathToUTF8(folder / "reblue.log")));
    REX_TRY_VOID(logger.file_parts.Lock(kLogParts));
    REX_TRY_VOID(logger.folder_budget.Lock(kLogParts * kLogPartBytes));
  }
  return rex::Ok();
}
} // namespace bd::platform::ios

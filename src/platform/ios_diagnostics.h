#pragma once

#include <filesystem>
#include <rex/result.h>

namespace bd::platform::ios {

struct LogPreferences {
  enum class Mode { Off, Normal, Detailed };
  Mode mode = Mode::Normal;
  bool clear = false;
};

inline constexpr int kLogParts = 8; // includes the current reblue.log
inline constexpr int kLogPartBytes = 4 * 1024 * 1024;

LogPreferences ReadLogPreferences();

// Called during OnConfigure, before the SDK opens its file sink.
rex::Result<void> ConfigureDiagnostics(const std::filesystem::path &documents,
                                       LogPreferences prefs);

} // namespace bd::platform::ios

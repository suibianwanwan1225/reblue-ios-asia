#pragma once

#include <filesystem>
#include <rex/result.h>

namespace bd::platform::ios {

enum class LogMode { Off, Normal, Detailed };

inline constexpr int kLogParts = 8; // includes the current reblue.log
inline constexpr int kLogPartBytes = 4 * 1024 * 1024;

LogMode ReadLogMode();

// OnConfigure starts a fresh session, including when file logging is disabled.
rex::Result<void> ConfigureDiagnostics(const std::filesystem::path &documents,
                                       LogMode mode);

// A title restart reuses the SDK logger, unlike a cold launch.
rex::Result<void> RestartDiagnostics(const std::filesystem::path &documents);

} // namespace bd::platform::ios

#pragma once

#include <filesystem>
#include <system_error>

#include <rex/platform/process.h>

namespace bd::platform::ios {

// ReXGlue's POSIX settings lock otherwise goes to /tmp, outside the app
// container. Only the lock is transient; the profile stays in Documents.
inline bool ConfigureSettingsLocks(const std::filesystem::path &temporary) {
  std::error_code ec;
  return temporary.is_absolute() && std::filesystem::is_directory(temporary, ec) &&
         rex::platform::SetEnvironmentValue("XDG_RUNTIME_DIR", temporary.string());
}

} // namespace bd::platform::ios

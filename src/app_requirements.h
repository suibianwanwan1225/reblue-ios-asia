#pragma once

#include <rex/app_info.h>

namespace bd {
// Plume presents the frames. The SDK still provides the graphics system, without Xenos.
inline constexpr rex::AppSysRequirements kAppRequirements{
    .graphics_family = rex::GraphicsFamily::kNone, .audio = true, .input = true, .ui = true};
} // namespace bd

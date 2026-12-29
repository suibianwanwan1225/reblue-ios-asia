#pragma once

#include "app_requirements.h"
#include <rex/app/title_app.h>
#include <rex/kernel/recompiled_module.h>
#include <rex/ui/ui_system.h>
#include <temp_folder.h>

namespace reblue::test {

// Exercise the title app up to the point where a game would be launched. The SDK
// requires a persistent code module even when LaunchTitle is never called.
class RuntimeApp final : public rex::app::TitleApp {
  static rex::kernel::RecompiledModule &EmptyModule() {
    static rex::kernel::RecompiledModule code("test_code", {});
    return code;
  }

public:
  RuntimeApp() : TitleApp("reblue_check", EmptyModule()) {}
  rex::test::TempFolder folder{"reblue_check_"};

private:
  rex::AppSysRequirements GetRequirements() const override { return bd::kAppRequirements; }

  rex::Result<void> OnConfigure(rex::SettingsRegistry &) override {
    constexpr auto layer = rex::SettingLayer::kTitle;
    REX_TRY_VOID(root.SetText(layer, folder.path.string()));
    return rex::Ok();
  }

  // A failed CI run must never wait for a dialog to be dismissed.
  void ReportError(std::string_view message) override { App::ReportError(message); }
};
} // namespace reblue::test

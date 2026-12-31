#include "check.h"
#include "core/app_root.h"
#include "platform/ios_documents.h"
#include "platform/ios_settings.h"
#include "runtime_app.h"

#include <rex/gpu/graphics_system.h>
#include <rex/settings_registry.h>

namespace {
namespace fs = std::filesystem;
using reblue::test::RuntimeApp;

bool CheckSettings(RuntimeApp &app, const rex::CLIArgList &args) {
  using namespace bd::platform::ios;
  const auto documents = app.folder.path / "Documents";
  const auto temp = app.folder.path / "private tmp";
  const auto profile = documents / "profiles/default" / bd::kConfigFileName;
  CHECK(PrepareStorage(documents).empty());
  CHECK(!ConfigureSettingsLocks({}));
  CHECK(!ConfigureSettingsLocks(temp));
  CHECK(fs::create_directory(temp));
  CHECK(ConfigureSettingsLocks(temp));
  CHECK(app.Init(args));

  auto &resolution = app.GetUI().GetSettings().resolution;
  auto &limit = app.GetGraphics().GetSettings().frame_limit;
  CHECK(resolution.Set(rex::SettingLayer::kRuntime, "1920x1080"));
  CHECK(limit.Set(rex::SettingLayer::kRuntime, 60.0));
  CHECK(REX_SETTINGS().Save(profile));
  CHECK(fs::is_regular_file(profile));
  bool lockedInContainer = false;
  for (const auto &entry : fs::directory_iterator(temp)) {
    const auto name = entry.path().filename().string();
    if (name.starts_with("rex-settings-") && name.ends_with(".lock"))
      lockedInContainer = true;
  }
  CHECK(lockedInContainer);

  // Read from disk before shutdown; neither the UI nor an exit callback can
  // supply the values. The file must survive a fresh temporary directory.
  CHECK(resolution.Reset() && limit.Reset());
  CHECK(resolution.Get().empty() && limit.Get() == 0);
  const auto next = app.folder.path / "next tmp";
  CHECK(fs::create_directory(next));
  CHECK(ConfigureSettingsLocks(next));
  CHECK(REX_SETTINGS().Load(profile, rex::SettingLayer::kFile));
  CHECK(resolution.Get() == "1920x1080" && limit.Get() == 60);
  return true;
}

int Run(RuntimeApp &app, const rex::CLIArgList &args) {
  const bool passed = CheckSettings(app, args);
  const int code = app.Shutdown();
  return passed && !code ? 0 : 1;
}
} // namespace

REX_TITLE_APP_MAIN(reblue::test::RuntimeApp, Run)

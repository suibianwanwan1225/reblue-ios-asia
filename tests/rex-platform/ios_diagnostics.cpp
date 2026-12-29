#include "check.h"
#include "platform/ios_diagnostics.h"
#include "platform/ios_documents.h"
#include "runtime_app.h"

#include <rex/logging/log_category.h>
#include <rex/logging/logger.h>

#include <cstdlib>
#include <fstream>
#include <iterator>
#include <string>

namespace {
namespace fs = std::filesystem;
using namespace bd::platform::ios;
using reblue::test::RuntimeApp;

class DiagnosticApp final : public RuntimeApp {
public:
  LogMode mode = LogMode::Normal;
  bool configured = false;

  rex::Result<void> OnConfigure(rex::SettingsRegistry &settings) override {
    REX_TRY_VOID(RuntimeApp::OnConfigure(settings));
    configured = ConfigureDiagnostics(folder.path, mode).has_value();
    // Simulate importing desktop log settings after iOS applies its policy.
    auto &logger = rex::GetLogger();
    constexpr auto file = rex::SettingLayer::kFile;
    (void)logger.file.Set(file, true);
    (void)logger.file_name.Set(file, (folder.path / "redirected.log").string());
    (void)logger.folder_budget.Set(file, 0);
    (void)logger.file_parts.Set(file, 0);
    REXLOG_INFO("startup before opening file");
    return rex::Ok();
  }
};

std::string Read(const fs::path &path) {
  std::ifstream input(path, std::ios::binary);
  return {std::istreambuf_iterator<char>(input), std::istreambuf_iterator<char>()};
}

bool CheckLogs(DiagnosticApp &app, const rex::CLIArgList &args, std::string_view test) {
  const auto root = app.folder.path;
  const auto logs = root / "logs";
  const auto current = logs / "reblue.log";
  const auto previous = logs / "reblue.1.log";
  const auto unrelated = logs / "notes.log";
  const auto save = root / "profiles/default/saves/slot";
  CHECK(PrepareStorage(root).empty());
  CHECK(std::ofstream(save) << "saved game");
  CHECK(std::ofstream(unrelated) << "private");
  CHECK(std::ofstream(current) << "previous launch");
  const auto part = [&logs](int i) {
    return logs / ("reblue." + std::to_string(i) + ".log");
  };
  for (int i = 1; i < kLogParts; ++i)
    CHECK(std::ofstream(part(i)) << "old archive");
  if (test == "rotation") {
    app.mode = LogMode::Detailed;
  } else if (test == "disabled") {
    app.mode = LogMode::Off;
  } else if (test == "blocked") {
    fs::remove(previous);
    fs::create_symlink(save, previous);
  } else if (test == "hardlink") {
    fs::remove(previous);
    fs::create_hard_link(save, previous);
  }
  CHECK(app.Init(args));
  CHECK(app.configured == (test != "blocked" && test != "hardlink"));
  REXLOG_INFO("application running");
  REXLOG_DEBUG("detailed message");
  rex::log::Flush();
  CHECK(!fs::exists(root / "redirected.log"));
  CHECK(Read(save) == "saved game" && Read(unrelated) == "private");
  if (test == "blocked")
    return Read(current) == "previous launch" && fs::is_symlink(previous);
  if (test == "hardlink")
    return Read(current) == "previous launch" && fs::equivalent(save, previous);
  for (int i = 1; i < kLogParts; ++i)
    CHECK(!fs::exists(part(i)));
  if (test == "disabled") {
    CHECK(!fs::exists(current));
    CHECK(RestartDiagnostics(root));
    REXLOG_WARN("disabled after restart");
    rex::log::Flush();
    return !fs::exists(current) && Read(save) == "saved game";
  }
  const auto text = Read(current);
  CHECK(!text.contains("previous launch") && !text.contains("old archive"));
  CHECK(text.contains("startup before opening file") && text.contains("application running"));
  CHECK(text.contains("detailed message") == (test == "rotation"));
  if (test == "normal")
    return true;
  if (test == "restart_blocked") {
    fs::create_symlink(save, previous);
    CHECK(!RestartDiagnostics(root));
    REXLOG_WARN("cannot reopen");
    rex::log::Flush();
    return Read(current) == text && fs::is_symlink(previous) && Read(save) == "saved game";
  }

  // Exceed the entire budget in one launch, not by restarting the app.
  const std::string payload(60 * 1024, 'a');
  for (int i = 0; i < 640; ++i)
    REXLOG_INFO("{} {}", i, payload);
  REXLOG_INFO("{}", std::string(kLogPartBytes + 1, 'x'));
  REXLOG_INFO("end of run");
  rex::log::Flush();
  const auto latest = Read(current);
  CHECK(latest.contains("[truncated]") && latest.contains("end of run"));
  CHECK(!latest.contains("startup before opening file"));
  int count = 0;
  for (const auto &entry : fs::directory_iterator(logs)) {
    if (entry.path() == unrelated)
      continue;
    CHECK(entry.is_regular_file() && entry.file_size() <= kLogPartBytes);
    ++count;
  }
  CHECK(count == kLogParts && Read(previous) != "previous launch");
  // A title restart reuses the logger. Do not replay old messages or keep
  // writing through stale handles. A second restart must behave identically.
  for (int run = 1; run <= 2; ++run) {
    REXLOG_INFO("unflushed before restart");
    CHECK(RestartDiagnostics(root));
    REXLOG_DEBUG("fresh title {}", run);
    rex::log::Flush();
    const auto fresh = Read(current);
    CHECK(fresh.contains("fresh title " + std::to_string(run)));
    CHECK(!fresh.contains("end of run") && !fresh.contains("unflushed before restart"));
    CHECK(run == 1 || !fresh.contains("fresh title 1"));
    for (int i = 1; i < kLogParts; ++i)
      CHECK(!fs::exists(part(i)));
  }
  CHECK(Read(save) == "saved game" && Read(unrelated) == "private");
  return true;
}

int Run(DiagnosticApp &app, const rex::CLIArgList &args) {
  const auto *name = std::getenv("LOG_CASE");
  const bool ok = name && CheckLogs(app, args, name);
  const int result = app.Shutdown();
  return ok && !result ? 0 : 1;
}
} // namespace

REX_TITLE_APP_MAIN(DiagnosticApp, Run)

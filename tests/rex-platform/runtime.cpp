#include "check.h"
#include "runtime_app.h"
#include <SDL3/SDL.h>
#include <rex/apu/audio_system.h>
#include <rex/filesystem/file_system_factory.h>
#include <rex/gpu/graphics_system.h>

#include <array>
#include <atomic>
#include <chrono>
#include <fstream>
#include <thread>

namespace {
using reblue::test::RuntimeApp;

bool CheckFiles(const std::filesystem::path &game) {
  CHECK(std::filesystem::create_directory(game));
  CHECK(std::ofstream(game / "Menu.dat", std::ios::binary).write("TW", 2));
  auto *factory = REX_FILES();
  CHECK(factory);
  auto files = factory->Create();
  CHECK(files && files->ConfigureStandardMounts({.game_root = game}));
  auto opened = files->Open("game:\\menu.dat", {});
  CHECK(opened);
  std::array<u8, 2> bytes{};
  auto read = opened->file->Read(bytes, 0);
  CHECK(read && *read == bytes.size() && bytes[0] == 'T' && bytes[1] == 'W');
  CHECK(!opened->file->Write(bytes, 0));
  CHECK(!files->Remove("game:\\Menu.dat") && std::filesystem::exists(game / "Menu.dat"));
  return true;
}

bool CheckAudio(rex::apu::IAudioSystem &audio) {
  CHECK(SDL_GetCurrentAudioDriver() && std::string_view(SDL_GetCurrentAudioDriver()) == "dummy");
  std::atomic<unsigned> played{0};
  auto stream = audio.OpenStream([&] { ++played; });
  CHECK(stream);
  std::array<float, rex::apu::kAudioFrameSamples> silence{};
  const auto submitted = audio.Submit(*stream, silence);
  const auto deadline = std::chrono::steady_clock::now() + std::chrono::seconds(3);
  while (submitted && !played && std::chrono::steady_clock::now() < deadline)
    std::this_thread::sleep_for(std::chrono::milliseconds(5));
  audio.CloseStream(*stream);
  CHECK(submitted && played == 1 && audio.GetStats().open_streams == 0);
  return true;
}

bool CheckRuntime(RuntimeApp &app, const rex::CLIArgList &args) {
  CHECK(app.Init(args));
  CHECK(app.GetPhase() == rex::app::AppPhase::kRunning);
  CHECK(SDL_GetCurrentVideoDriver() && std::string_view(SDL_GetCurrentVideoDriver()) == "offscreen");
  CHECK(app.GetUI().HasWindow() && app.RunFrame());
  CHECK(!app.GetGraphics().HasDriver());
  const auto frames = app.GetGraphics().GetFrameStats().frame_count;
  app.GetGraphics().ReportFrame();
  CHECK(app.GetGraphics().GetFrameStats().frame_count == frames + 1);
  CHECK(CheckFiles(app.folder.path / "game"));
  CHECK(CheckAudio(app.GetAudio()));
  return true;
}

int Run(RuntimeApp &app, const rex::CLIArgList &args) {
  const bool passed = CheckRuntime(app, args);
  const int code = app.Shutdown();
  return passed && !code && !SDL_WasInit(SDL_INIT_VIDEO | SDL_INIT_AUDIO) ? 0 : 1;
}
} // namespace

REX_TITLE_APP_MAIN(reblue::test::RuntimeApp, Run)

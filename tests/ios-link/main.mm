// Link check only. No title, ROM, signing identity or running device required.
#include "platform/ios_documents.h"
#include "platform/ios_window.h"
#include "platform/native_window.h"
#include "runtime_app.h"
#include <SDL3/SDL_video.h>
#include <plume_apple.h>
#include <rex/chrono.h>
#include <rex/input_keys.h>
#include <rex/kernel/heap.h>
#include <rex/platform/thread.h>
#include <SDL3/SDL_main.h>

namespace plume {
std::unique_ptr<RenderInterface> CreateVulkanInterface();
}

int CheckDevice(reblue::test::RuntimeApp &app, const rex::CLIArgList &args) {
  @autoreleasepool {
    if (!rex::Clock::GetHostTickFrequency() || !rex::ParseInputSource("PadStart") ||
        rex::platform::Fiber::GetCurrent())
      return 5;
    // Force a real kernel import in the device executable. Execution is tested on the host.
    static_assert(rex::memory::detail::kPhysicalOffsetInCode);
    {
      rex::kernel::GuestAddressSpace memory;
      if (!memory.Initialize() || !memory.GetFileName().empty())
        return 6;
    }
    const auto docs = bd::platform::ios::DocumentsDirectory();
    const auto bundle = bd::platform::ios::BundleDirectory();
    if (docs.empty() || bundle.empty())
      return 1;
    if (!app.Init(args) || !app.GetUI().HasWindow())
      return 7;
    const auto native = app.GetUI().GetNativeWindow();
    if (!native || native->type != rex::NativeWindow::Type::kUIKit || !native->window ||
        !native->layer || !native->sdl)
      return 8;
    const auto again = app.GetUI().GetNativeWindow();
    if (!again || again->layer != native->layer)
      return 10;
    // Refer to the same entry point as gpu/device.cpp so the linker actually
    // pulls the Vulkan backend out of the static Plume archive.
    auto renderer = plume::CreateVulkanInterface();
    if (!renderer)
      return 4;
    auto surface = bd::platform::ToRenderWindow(*native);
    if (!surface)
      return 2;
    plume::CocoaWindow window(surface->window);
    plume::CocoaWindowAttributes size{};
    window.getWindowAttributes(&size);
    bd::platform::ios::ReleaseMetalView();
    int width = 0, height = 0;
    if (!SDL_GetWindowSizeInPixels(static_cast<SDL_Window *>(native->sdl), &width, &height))
      return 9;
    return width > 0 && height > 0 && size.width == width && size.height == height ? 0 : 3;
  }
}

int RunCheck(reblue::test::RuntimeApp &app, const rex::CLIArgList &args) {
  const int result = CheckDevice(app, args);
  const int shutdown = app.Shutdown();
  return result ? result : shutdown;
}

REX_TITLE_APP_MAIN(reblue::test::RuntimeApp, RunCheck)

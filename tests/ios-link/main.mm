// Link check only. No title, ROM, signing identity or running device required.
#include "platform/ios_documents.h"
#include "platform/ios_window.h"
#include "platform/native_window.h"
#include <SDL3/SDL_gamepad.h>
#include <plume_apple.h>
#include <rex/chrono.h>
#include <rex/input_keys.h>
#include <rex/kernel/heap.h>
#include <rex/platform/thread.h>
#import <QuartzCore/CAMetalLayer.h>

namespace plume {
std::unique_ptr<RenderInterface> CreateVulkanInterface();
}

int main() {
  @autoreleasepool {
    if (!rex::Clock::GetHostTickFrequency() || !rex::ParseInputSource("PadStart") ||
        rex::platform::Fiber::GetCurrent())
      return 5;
    // Force a real kernel import in the device executable. Execution is tested on the host.
    static_assert(rex::memory::detail::kPhysicalOffsetInCode);
    rex::kernel::GuestAddressSpace memory;
    if (!memory.Initialize() || !memory.GetFileName().empty())
      return 6;
    const auto docs = bd::platform::ios::DocumentsDirectory();
    const auto bundle = bd::platform::ios::BundleDirectory();
    if (docs.empty() || bundle.empty())
      return 1;
    // Refer to the same entry point as gpu/device.cpp so the linker actually
    // pulls the Vulkan backend out of the static Plume archive.
    auto renderer = plume::CreateVulkanInterface();
    if (!renderer)
      return 4;
    CAMetalLayer *layer = [CAMetalLayer layer];
    layer.drawableSize = CGSizeMake(1280, 720);
    rex::NativeWindow native{};
    native.layer = (__bridge void *)layer;
    auto surface = bd::platform::ToRenderWindow(native);
    if (!surface)
      return 2;
    plume::CocoaWindow window(surface->window);
    plume::CocoaWindowAttributes size{};
    window.getWindowAttributes(&size);
    bd::platform::ios::ReleaseMetalView();
    int count = 0;
    SDL_free(SDL_GetGamepads(&count));
    return size.width == 1280 && size.height == 720 ? 0 : 3;
  }
}

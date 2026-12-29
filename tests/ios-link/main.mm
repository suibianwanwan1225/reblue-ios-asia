// Link check only. No title, ROM, signing identity or running device required.
#include "platform/ios_documents.h"
#include "platform/ios_window.h"
#include "platform/native_window.h"
#include <SDL3/SDL_gamepad.h>
#include <plume_apple.h>
#import <QuartzCore/CAMetalLayer.h>

int main() {
  @autoreleasepool {
    const auto docs = bd::platform::ios::DocumentsDirectory();
    const auto bundle = bd::platform::ios::BundleDirectory();
    if (docs.empty() || bundle.empty())
      return 1;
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

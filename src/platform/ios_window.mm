#include "platform/native_window.h"
#include "platform/ios_window.h"
#include <SDL3/SDL_metal.h>
#include <SDL3/SDL_video.h>
#import <UIKit/UIKit.h>
#import <QuartzCore/CAMetalLayer.h>

namespace bd::platform {
namespace {
// Only the fallback view belongs to us. The SDK owns native.layer.
SDL_MetalView ownedView = nullptr;
}

void ios::ReleaseMetalView() {
  if (ownedView) {
    SDL_Metal_DestroyView(ownedView);
    ownedView = nullptr;
  }
}

std::optional<plume::RenderWindow>
ToRenderWindow(const rex::NativeWindow &native) {
  if (![NSThread isMainThread])
    return std::nullopt;
  void *layer = native.layer;
  if (!layer && native.sdl) {
    auto *sdl = static_cast<SDL_Window *>(native.sdl);
    if (!ownedView)
      ownedView = SDL_Metal_CreateView(sdl);
    if (ownedView) {
      UIView *view = (__bridge UIView *)ownedView;
      view.autoresizingMask =
          UIViewAutoresizingFlexibleWidth | UIViewAutoresizingFlexibleHeight;
      if (view.superview)
        view.frame = view.superview.bounds;
      [view layoutIfNeeded];
      layer = SDL_Metal_GetLayer(ownedView);
    }
  }
  if (!layer)
    return std::nullopt;
  // ios_surface.mm consumes the first field, vkCreateMetalSurfaceEXT the second.
  return plume::RenderWindow{layer, layer};
}
} // namespace bd::platform

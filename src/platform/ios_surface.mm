#include <plume_apple.h>
#import <QuartzCore/CAMetalLayer.h>

// Plume's Vulkan swap chain only asks this wrapper for the drawable extent.
// Use the layer, not UIKit window bounds in points, on the render thread.
namespace plume {

RenderDeviceVendor getRenderDeviceVendor(uint64_t) {
  return RenderDeviceVendor::APPLE;
}

CocoaWindow::CocoaWindow(void *layer)
    : windowHandle(layer), cachedAttributes{}, cachedRefreshRate(0) {}
CocoaWindow::~CocoaWindow() = default;

void CocoaWindow::getWindowAttributes(CocoaWindowAttributes *out) const {
  CAMetalLayer *layer = (__bridge CAMetalLayer *)windowHandle;
  const CGSize size = layer.drawableSize;
  *out = {0, 0, static_cast<int>(size.width), static_cast<int>(size.height)};
}

int CocoaWindow::getRefreshRate() const { return cachedRefreshRate.load(); }
void CocoaWindow::toggleFullscreen() {}

} // namespace plume

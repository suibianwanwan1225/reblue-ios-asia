#include "engine/hud/loading_wheel.h"
#include "check.h"

#include <string_view>

namespace {
struct Wheel {
  double x = 80, y = 580;
  void SetFloat(std::string_view name, double value) {
    if (name == "pos.x")
      x = value;
    if (name == "pos.y")
      y = value;
  }
};

bool CheckResize() {
  // The same animation survives hiding the wheel and changing the resolution.
  Wheel wheel;
  using bd::engine::AnchorLoadingWheel;
  AnchorLoadingWheel(wheel, 140, 0);
  CHECK(wheel.x == -60 && wheel.y == 580);
  AnchorLoadingWheel(wheel, 0, 0);
  CHECK(wheel.x == 80 && wheel.y == 580);
  AnchorLoadingWheel(wheel, 0, 40);
  AnchorLoadingWheel(wheel, 0, 40);
  CHECK(wheel.x == 80 && wheel.y == 620);
  AnchorLoadingWheel(wheel, 0, 0);
  CHECK(wheel.x == 80 && wheel.y == 580);
  return true;
}
} // namespace

int main() { return CheckResize() ? 0 : 1; }

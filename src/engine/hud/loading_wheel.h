#pragma once

namespace bd::engine {

// Authored in bd_system/loader/Nowloading.csv, in 1280x720 canvas units.
template <class Variables>
void AnchorLoadingWheel(Variables &bag, float overX, float overY) {
  // The animation retains both values across resizes, even while hidden.
  // A zero offset restores the authored position after leaving widescreen.
  bag.SetFloat("pos.x", 80.0 - overX);
  bag.SetFloat("pos.y", 580.0 + overY);
}

} // namespace bd::engine

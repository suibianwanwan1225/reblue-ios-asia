#include <rex/chrono.h>
#include <rex/input_keys.h>
#include <rex/platform/thread.h>

#include <cstdlib>
#include <string_view>

namespace {
using rex::platform::Fiber;

struct RoundTrip {
  Fiber *owner;
  Fiber *child = nullptr;
  int step = 0;
};

void RunChild(void *arg) {
  auto &state = *static_cast<RoundTrip *>(arg);
  // Force a stack-local value to survive transfer to the owner and back.
  volatile int local = 41;
  if (Fiber::GetCurrent() != state.child || state.step != 0)
    std::abort();
  state.step = 1;
  Fiber::SwitchTo(state.owner);
  if (Fiber::GetCurrent() != state.child || state.step != 2)
    std::abort();
  state.step = local + 1;
  Fiber::SwitchTo(state.owner);
  std::abort();
}

bool CheckFibers() {
  RoundTrip state{Fiber::ConvertCurrentThread()};
  if (!state.owner || Fiber::GetCurrent() != state.owner)
    return false;
  state.child = Fiber::Create(256 * 1024, RunChild, &state);
  if (!state.child)
    return false;
  Fiber::SwitchTo(state.child);
  if (Fiber::GetCurrent() != state.owner || state.step != 1)
    return false;
  state.step = 2;
  Fiber::SwitchTo(state.child);
  if (Fiber::GetCurrent() != state.owner || state.step != 42)
    return false;
  state.child->Destroy();
  state.owner->Destroy();
  return !Fiber::GetCurrent();
}

bool CheckPad() {
  using Button = rex::PadInput;
  for (const auto button : {Button::kDpadUp, Button::kDpadDown, Button::kDpadLeft,
                            Button::kDpadRight, Button::kA, Button::kB, Button::kStart}) {
    const auto name = rex::GetPadButtonName(button);
    const auto source = rex::ParseInputSource(name);
    if (!source || source->type != rex::InputSourceType::kPadButton ||
        source->code != static_cast<u16>(button) || rex::InputSourceToString(*source) != name)
      return false;
  }
  const auto stick = rex::ParseInputSource("LStick");
  return stick && stick->type == rex::InputSourceType::kPadAxes &&
         stick->code == static_cast<u16>(rex::PadAxes::kLeft) &&
         rex::GetPadButtonName(Button::kA) == "PadA" &&
         rex::GetPadButtonName(Button::kB) == "PadB" && !rex::ParseInputSource("PadInvalid");
}
} // namespace

int main(int argc, char **argv) {
  if (argc != 2)
    return 2;
  const std::string_view which = argv[1];
  if (which == "fibers")
    return CheckFibers() ? 0 : 1;
  if (which == "pad")
    return CheckPad() ? 0 : 1;
  if (which == "clock") {
    const auto first = rex::Clock::GetHostTickCount();
    return rex::Clock::GetHostTickFrequency() && rex::Clock::GetHostTickCount() >= first ? 0 : 1;
  }
  return 2;
}

#include "check.h"
#include "sdl_drivers.h"
#include <SDL3/SDL.h>

#include <algorithm>
#include <string_view>
#include <vector>

namespace {
using namespace rex::hid;

bool CheckPad(IInputDriver &input, PadDeviceID &last) {
  SDL_VirtualJoystickDesc desc;
  SDL_INIT_INTERFACE(&desc);
  desc.type = SDL_JOYSTICK_TYPE_GAMEPAD;
  desc.name = "Reblue test controller";
  desc.naxes = SDL_GAMEPAD_AXIS_COUNT;
  desc.nbuttons = SDL_GAMEPAD_BUTTON_COUNT;
  desc.button_mask = 0x7fff;
  desc.axis_mask = 0x3f;
  const auto instance = SDL_AttachVirtualJoystick(&desc);
  CHECK(instance);
  auto *stick = SDL_OpenJoystick(instance);
  CHECK(stick);

  std::vector<PadDevice> devices;
  input.EnumerateDevices(devices);
  const auto device = std::ranges::find(devices, desc.name, &PadDevice::name);
  CHECK(device != devices.end() && device->id != last);
  last = device->id;
  const auto initial = input.GetDeviceState(last);
  CHECK(initial && !initial->buttons && !input.TakeDevicePresses(last));

  constexpr struct {
    SDL_GamepadButton button;
    u16 bit;
  } bindings[] = {
      {SDL_GAMEPAD_BUTTON_START, kPadStart},         {SDL_GAMEPAD_BUTTON_SOUTH, kPadA},
      {SDL_GAMEPAD_BUTTON_EAST, kPadB},              {SDL_GAMEPAD_BUTTON_DPAD_UP, kPadDPadUp},
      {SDL_GAMEPAD_BUTTON_DPAD_DOWN, kPadDPadDown},  {SDL_GAMEPAD_BUTTON_DPAD_LEFT, kPadDPadLeft},
      {SDL_GAMEPAD_BUTTON_DPAD_RIGHT, kPadDPadRight}};
  for (const auto [button, bit] : bindings) {
    CHECK(SDL_SetJoystickVirtualButton(stick, button, true));
    const auto down = input.GetDeviceState(last);
    CHECK(down && down->buttons == bit);
    CHECK(input.TakeDevicePresses(last) == bit && !input.TakeDevicePresses(last));
    CHECK(SDL_SetJoystickVirtualButton(stick, button, false));
    const auto up = input.GetDeviceState(last);
    CHECK(up && !up->buttons && !input.TakeDevicePresses(last));
  }
  // Disconnect while holding a button. Neither the old id nor the next connection may latch it.
  CHECK(SDL_SetJoystickVirtualButton(stick, SDL_GAMEPAD_BUTTON_SOUTH, true));
  const auto held = input.GetDeviceState(last);
  CHECK(held && held->buttons == kPadA);
  SDL_CloseJoystick(stick);
  CHECK(SDL_DetachVirtualJoystick(instance));
  CHECK(!input.GetDeviceState(last) && !input.TakeDevicePresses(last));
  return true;
}

bool Run() {
  // Only the display is synthetic. Events go through the actual SDL3 input provider.
  CHECK(REX_SETTINGS().SetText(rex::SettingLayer::kTitle, "ui.sdl.video_driver", "dummy"));
  reblue::test::SDLDrivers drivers;
  CHECK(drivers.Start());
  CHECK(SDL_GetCurrentVideoDriver() && std::string_view(SDL_GetCurrentVideoDriver()) == "dummy");
  const auto native = drivers.ui->GetNativeWindow();
  CHECK(native && native->sdl);
  PadDeviceID last = kInvalidPadDeviceID;
  CHECK(CheckPad(*drivers.input, last));
  CHECK(CheckPad(*drivers.input, last));
  drivers.ui->CloseUIWindow();
  CHECK(!drivers.ui->GetNativeWindow());
  return true;
}
} // namespace

int main() { return Run() ? 0 : 1; }

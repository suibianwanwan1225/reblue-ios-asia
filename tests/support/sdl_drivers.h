#pragma once

#include <cstdio>
#include <memory>

#include <rex/hid/input_driver.h>
#include <rex/logging/logger.h>
#include <rex/settings_registry.h>
#include <rex/ui/ui_driver.h>

#include "base/driver_context.h"
#include "base/module_registration.h"

namespace reblue::test {

// Load the SDK plugins through the same module loader as the app. Keep the libraries alive
// until both drivers and their SDL objects have been destroyed.
class SDLDrivers {
  rex::ModuleGroup modules_;
  rex::AppDriverContext context_{REX_SETTINGS(), REX_LOGGER()};

  template <class Driver>
  std::unique_ptr<Driver> Create(rex::DriverType type) {
    for (auto *entry : rex::test::GetRegistrations(modules_, type)) {
      if (entry->name == "sdl3")
        return std::unique_ptr<Driver>(static_cast<Driver *>(entry->create().release()));
    }
    return {};
  }

  static bool Check(const rex::Result<void> &result) {
    if (!result)
      std::fprintf(stderr, "%s\n", result.error().message.c_str());
    return result.has_value();
  }

public:
  std::unique_ptr<rex::ui::IUIDriver> ui;
  std::unique_ptr<rex::hid::IInputDriver> input;

  bool Start() {
    if (!Check(modules_.Load("rexui-sdl3")) || !Check(modules_.Load("rexhid-sdl3")) ||
        !Check(modules_.Connect()))
      return false;
    ui = Create<rex::ui::IUIDriver>(rex::DriverType::kUI);
    input = Create<rex::hid::IInputDriver>(rex::DriverType::kInput);
    if (!ui || !input || !Check(ui->Initialize(context_)))
      return false;
    rex::ui::WindowConfig window;
    window.fullscreen = false;
    return Check(ui->OpenWindow(window)) && Check(input->Initialize(context_));
  }

  ~SDLDrivers() {
    if (input)
      input->Shutdown();
    if (ui)
      ui->Shutdown();
  }
};
} // namespace reblue::test

# Libraries needed by rex::app::App::Init, including modules discovered via rexbase.
# Reblue uses Plume for presentation and requires no Xenos driver.
set(REBLUE_REX_RUNTIME
    rex::base rex::ppc rex::kernel rex::app
    rex::filesystem rex::xam rex::xbdm rex::gpu
    rex::ui rex::ui-sdl3 rex::hid rex::hid-sdl3 rex::apu rex::apu-sdl3)

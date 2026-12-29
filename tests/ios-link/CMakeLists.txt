cmake_minimum_required(VERSION 3.25)
project(ReblueIOSCheck LANGUAGES C CXX OBJC OBJCXX)
if(NOT CMAKE_SYSTEM_NAME STREQUAL "iOS" OR NOT CMAKE_OSX_ARCHITECTURES STREQUAL "arm64")
    message(FATAL_ERROR "Use the iPhoneOS arm64 toolchain")
endif()

get_filename_component(repo "${CMAKE_CURRENT_SOURCE_DIR}/../.." ABSOLUTE)
include("${repo}/cmake/ios_platform.cmake")
include("${repo}/cmake/ios_plume.cmake")
include("../rex_kernel.cmake")
add_subdirectory("${SDL_SOURCE}" sdl EXCLUDE_FROM_ALL)
reblue_ios_plume()
add_executable(ios-check MACOSX_BUNDLE main.mm)
reblue_link_rex_test(ios-check rex::kernel)
target_link_libraries(ios-check PRIVATE plume)
target_include_directories(ios-check PRIVATE "${repo}/src")
reblue_ios_platform(ios-check)
set_target_properties(ios-check PROPERTIES
    MACOSX_BUNDLE_GUI_IDENTIFIER local.reblue.check
    MACOSX_BUNDLE_INFO_PLIST "${repo}/res/ios/Info.plist.in"
    MACOSX_BUNDLE_SHORT_VERSION_STRING 1.0.0 MACOSX_BUNDLE_BUNDLE_VERSION 1)

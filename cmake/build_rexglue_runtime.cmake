# Source-only SDK for the iOS application and its native host tests. Only the
# native codegen build needs the desktop tools and the Xenos renderer.
if(NOT EXISTS "${REXSDK_DIR}/src/base/clock_posix.cpp")
    message(FATAL_ERROR "Set REXSDK_DIR to the patched ReXGlue 0.15.0 source tree")
endif()
if(SDL_SOURCE)
    add_subdirectory("${SDL_SOURCE}" sdl EXCLUDE_FROM_ALL)
endif()
if(CMAKE_SYSTEM_NAME STREQUAL "iOS" AND NOT TARGET SDL3::SDL3)
    message(FATAL_ERROR "Set SDL_SOURCE to the SDL 3.4.14 source directory")
endif()
set(REXGLUE_PLATFORM_ONLY ON)
set(REXGLUE_BUILD_TESTS OFF)
set(REXGLUE_ENABLE_TRACY OFF)
# init.cpp references GetPerfSettings and CloseCSV even in Release.
set(REXGLUE_ENABLE_PERF_COUNTERS ON)
add_subdirectory("${REXSDK_DIR}" rexglue-sdk EXCLUDE_FROM_ALL)
if(TARGET SDL3::SDL3 AND (NOT TARGET rex::sdk OR NOT TARGET rex::xenos
        OR NOT COMMAND rexglue_setup_host_library OR NOT COMMAND rexglue_setup_target))
    message(FATAL_ERROR "Apply patches/rexglue/ios-runtime.patch to a clean ReXGlue v0.15.0")
endif()

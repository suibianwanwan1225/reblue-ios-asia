cmake_minimum_required(VERSION 3.25)
project(ReblueIOSCheck LANGUAGES C CXX)
if(NOT CMAKE_SYSTEM_NAME STREQUAL "iOS" OR NOT CMAKE_OSX_ARCHITECTURES STREQUAL "arm64"
        OR NOT CMAKE_SYSTEM_PROCESSOR STREQUAL "arm64")
    message(FATAL_ERROR "Use the iPhoneOS arm64 toolchain")
endif()

# Keep all fixtures private to this test build, including in a developer's
# existing checkout with real host-generated files and installed game data.
set(fixtures "${CMAKE_CURRENT_BINARY_DIR}/fixtures")
find_program(PYTHON3 python3 REQUIRED)
execute_process(COMMAND "${PYTHON3}" "${CMAKE_CURRENT_SOURCE_DIR}/create_link_test_inputs.py" "${fixtures}"
                COMMAND_ERROR_IS_FATAL ANY)
set(REBLUE_IOS_CODEGEN_DIR "${fixtures}/code")
set(REBLUE_IOS_INPUTS "${fixtures}/shaders")
set(REBLUE_IOS_GAME_DIR "${fixtures}/game")
set(REBLUE_IOS_EXTERNAL_GAME OFF)
set(REBLUE_IOS_BUNDLE_ID local.reblue.check)
add_subdirectory(../.. app)
if(TARGET rex::rexglue OR TARGET rexgpu-xenos-vulkan OR TARGET XenosRecomp)
    message(FATAL_ERROR "Unexpected desktop tool or Xenos driver in the iOS application")
endif()
foreach(target reblue reblue_generated reblue_asia_recompiled)
    target_compile_definitions(${target} PRIVATE REBLUE_LINK_TEST)
endforeach()

# Consume desktop-generated sources. Never run a target arm64 tool on the host.
set(REBLUE_IOS_INPUTS "" CACHE PATH "Host Asia build's generated shader directory")
set(REBLUE_IOS_CODEGEN_DIR "${CMAKE_CURRENT_SOURCE_DIR}/out/asia/generated" CACHE PATH
    "Host Asia build's generated ReXGlue source directory")
set(REXGLUE_ENTRYPOINT_INCLUDE_DIR "${REBLUE_IOS_CODEGEN_DIR}")
if(NOT EXISTS "${REXGLUE_ENTRYPOINT_INCLUDE_DIR}/sources.cmake" OR
   NOT EXISTS "${REBLUE_IOS_INPUTS}/shader_cache_ios.cpp")
    message(FATAL_ERROR "Build reblue_ios_inputs on the host first, then point REBLUE_IOS_INPUTS at its generated directory.")
endif()
include("${REXGLUE_ENTRYPOINT_INCLUDE_DIR}/sources.cmake")
if(NOT GENERATED_SOURCES OR NOT GENERATED_PREFIX STREQUAL "reblue")
    message(FATAL_ERROR "Missing generated Asia sources")
endif()
set_property(GLOBAL PROPERTY REXGLUE_PROJECT_NAME reblue_asia)
set(REXGLUE_ENTRYPOINT_PREFIX "${GENERATED_PREFIX}")
set(REXGLUE_ENTRYPOINT_GENERATED_SOURCES ${GENERATED_SOURCES})
rexglue_recomp_options(REXGLUE_RECOMP_OPTIONS REXGLUE_RECOMP_OPTIMIZED)
add_custom_target(reblue_asia_codegen DEPENDS ${GENERATED_SOURCES})

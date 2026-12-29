# Build the SDK's real shared libraries for both the host tests and iPhoneOS link check.
if(SDL_SOURCE)
    add_subdirectory("${SDL_SOURCE}" sdl EXCLUDE_FROM_ALL)
endif()
set(REXGLUE_PLATFORM_ONLY ON)
set(REXGLUE_BUILD_TESTS OFF)
set(REXGLUE_ENABLE_TRACY OFF)
# init.cpp references GetPerfSettings and CloseCSV even in Release.
set(REXGLUE_ENABLE_PERF_COUNTERS ON)
add_subdirectory("${REXSDK_DIR}" rexglue-sdk EXCLUDE_FROM_ALL)

# Match rexglue_setup_target's new/delete forwarding across the executable and dylibs.
# These asset-free checks do not need code generation or desktop runtime staging.
function(reblue_link_rex_test target library)
    target_compile_features(${target} PRIVATE cxx_std_23)
    target_link_libraries(${target} PRIVATE ${library})
    rexglue_link_host_allocator(${target})
endfunction()

function(reblue_test_sdl_drivers target)
    target_include_directories(${target} PRIVATE "${CMAKE_CURRENT_FUNCTION_LIST_DIR}/support"
        "${REXSDK_DIR}/src" "${REXSDK_DIR}/tests/unit")
    target_link_libraries(${target} PRIVATE SDL3::SDL3)
    # ReXGlue discovers these modules alongside rexbase at run time.
    add_dependencies(${target} rex::ui-sdl3 rex::hid-sdl3)
endfunction()

function(reblue_link_rex_app target)
    include("${CMAKE_CURRENT_FUNCTION_LIST_DIR}/../cmake/rex_runtime.cmake")
    reblue_link_rex_test(${target} rex::app)
    target_include_directories(${target} PRIVATE "${CMAKE_CURRENT_FUNCTION_LIST_DIR}/support"
        "${CMAKE_CURRENT_FUNCTION_LIST_DIR}/../src" "${REXSDK_DIR}/tests")
    target_link_libraries(${target} PRIVATE SDL3::SDL3)
    add_dependencies(${target} ${REBLUE_REX_RUNTIME})
endfunction()

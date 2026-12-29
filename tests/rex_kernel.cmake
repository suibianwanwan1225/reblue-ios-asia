# Build the SDK's real shared libraries for both the host tests and iPhoneOS link check.
set(REXGLUE_KERNEL_ONLY ON)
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

# Build the SDK's real shared libraries for both the host tests and iPhoneOS link check.
set(REXGLUE_KERNEL_ONLY ON)
set(REXGLUE_BUILD_TESTS OFF)
set(REXGLUE_ENABLE_TRACY OFF)
# init.cpp references GetPerfSettings and CloseCSV even in Release.
set(REXGLUE_ENABLE_PERF_COUNTERS ON)
add_subdirectory("${REXSDK_DIR}" rexglue-sdk EXCLUDE_FROM_ALL)

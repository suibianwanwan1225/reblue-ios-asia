function(reblue_ios_plume)
    set(repo "${CMAKE_CURRENT_FUNCTION_LIST_DIR}/..")
    add_subdirectory("${repo}/thirdparty/plume" plume EXCLUDE_FROM_ALL)
    # Keep the pinned Vulkan implementation. The desktop Metal backend and
    # its NSWindow wrapper depend on AppKit/IOKit, unavailable on iPhone.
    get_target_property(sources plume SOURCES)
    list(FILTER sources EXCLUDE REGEX "(^|/)plume_(apple[.]mm|metal[.]cpp)$")
    set_property(TARGET plume PROPERTY SOURCES "${sources}")
    target_sources(plume PRIVATE "${repo}/src/platform/ios_surface.mm")
    set_target_properties(plume PROPERTIES OBJCXX_STANDARD 20)
endfunction()

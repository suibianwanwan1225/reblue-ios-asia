# Shared between the app and the asset-free iPhoneOS link check.
function(reblue_ios_platform target)
    set(platform "${CMAKE_CURRENT_FUNCTION_LIST_DIR}/../src/platform")
    target_sources(${target} PRIVATE
        "${platform}/ios_documents.mm" "${platform}/ios_window.mm")
    # rex/platform/native_window.h includes rex/types.h (std::byteswap).
    set_target_properties(${target} PROPERTIES
        OBJCXX_STANDARD 23 OBJCXX_STANDARD_REQUIRED YES OBJCXX_EXTENSIONS OFF
        INSTALL_RPATH "@executable_path/Frameworks" BUILD_WITH_INSTALL_RPATH ON)
    target_compile_definitions(${target} PRIVATE REBLUE_PLATFORM_IOS=1 REBLUE_MVK)
    target_link_libraries(${target} PRIVATE SDL3::SDL3
        "-framework UIKit" "-framework Foundation" "-framework QuartzCore"
        "-framework Metal" "-framework GameController")
    get_target_property(sdl_type SDL3::SDL3 TYPE)
    if(sdl_type STREQUAL "SHARED_LIBRARY")
        # Use the install name referenced by dyld, not the versioned build filename.
        add_custom_command(TARGET ${target} POST_BUILD
            COMMAND ${CMAKE_COMMAND} -E make_directory "$<TARGET_BUNDLE_DIR:${target}>/Frameworks"
            COMMAND ${CMAKE_COMMAND} -E copy_if_different "$<TARGET_FILE:SDL3::SDL3>"
                "$<TARGET_BUNDLE_DIR:${target}>/Frameworks/$<TARGET_SONAME_FILE_NAME:SDL3::SDL3>"
            VERBATIM)
    endif()
endfunction()

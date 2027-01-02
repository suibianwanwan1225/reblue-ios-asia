# Shared between the app and the asset-free iPhoneOS link check.
set(REBLUE_MOLTENVK_XCFRAMEWORK "" CACHE PATH "Dynamic iOS MoltenVK.xcframework")
set(REBLUE_IOS_APP_ICON "${CMAKE_CURRENT_LIST_DIR}/../res/reblue.png" CACHE FILEPATH
    "Square PNG for the iPhone and iPad app icons")
function(reblue_ios_platform target)
    set(platform "${CMAKE_CURRENT_FUNCTION_LIST_DIR}/../src/platform")
    target_sources(${target} PRIVATE
        "${platform}/ios_documents.mm" "${platform}/ios_window.mm")
    set(preferences "${CMAKE_CURRENT_FUNCTION_LIST_DIR}/../res/ios/Settings.bundle/Root.plist")
    target_sources(${target} PRIVATE "${preferences}")
    set_source_files_properties("${preferences}" PROPERTIES
        MACOSX_PACKAGE_LOCATION "Resources/Settings.bundle")
    # Ninja does not run Xcode's asset catalog step. Stage standalone icons
    # before signing, including for the app built with public link fixtures.
    find_program(PYTHON3 python3 REQUIRED)
    set(icons "${CMAKE_CURRENT_FUNCTION_LIST_DIR}/../tools/ios/app_icons.py")
    set_property(TARGET ${target} APPEND PROPERTY LINK_DEPENDS
        "${icons}" "${REBLUE_IOS_APP_ICON}" "${CMAKE_CURRENT_FUNCTION_LIST_DIR}/../res/ios/Info.plist.in")
    add_custom_command(TARGET ${target} POST_BUILD
        COMMAND "${PYTHON3}" "${icons}" "${REBLUE_IOS_APP_ICON}" "$<TARGET_BUNDLE_DIR:${target}>"
        VERBATIM)
    # rex/platform/native_window.h includes rex/types.h (std::byteswap).
    set_target_properties(${target} PROPERTIES
        OBJCXX_STANDARD 23 OBJCXX_STANDARD_REQUIRED YES OBJCXX_EXTENSIONS OFF
        INSTALL_RPATH "@executable_path/Frameworks" BUILD_WITH_INSTALL_RPATH ON)
    target_compile_definitions(${target} PRIVATE REBLUE_PLATFORM_IOS=1 REBLUE_MVK)
    target_link_libraries(${target} PRIVATE SDL3::SDL3
        "-framework UIKit" "-framework Foundation" "-framework QuartzCore"
        "-framework Metal" "-framework GameController")
    set(slice "${REBLUE_MOLTENVK_XCFRAMEWORK}/ios-arm64")
    set(mvk "${slice}/MoltenVK.framework")
    if(NOT EXISTS "${mvk}/MoltenVK" OR NOT EXISTS "${mvk}/Info.plist")
        message(FATAL_ERROR "REBLUE_MOLTENVK_XCFRAMEWORK must contain the dynamic ios-arm64/MoltenVK.framework")
    endif()
    # Plume uses volk/dlopen, so there are no direct Vulkan imports to retain
    # the framework. Make dyld load it from the bundle before volk runs.
    target_link_options(${target} PRIVATE "-F${slice}" "LINKER:-needed_framework,MoltenVK")
    set_property(TARGET ${target} APPEND PROPERTY LINK_DEPENDS
        "${mvk}/MoltenVK" "${mvk}/Info.plist")
    add_custom_command(TARGET ${target} POST_BUILD
        COMMAND ${CMAKE_COMMAND} -E copy_directory "${mvk}"
            "$<TARGET_BUNDLE_DIR:${target}>/Frameworks/MoltenVK.framework"
        VERBATIM)
    include("${CMAKE_CURRENT_FUNCTION_LIST_DIR}/rex_runtime.cmake")
    add_dependencies(${target} ${REBLUE_REX_RUNTIME})
    foreach(library IN ITEMS SDL3::SDL3 ${REBLUE_REX_RUNTIME})
        get_target_property(library_type ${library} TYPE)
        if(NOT library_type STREQUAL "SHARED_LIBRARY")
            continue()
        endif()
        # Runtime-loaded modules may be rebuilt without relinking the executable.
        set_property(TARGET ${target} APPEND PROPERTY LINK_DEPENDS "$<TARGET_FILE:${library}>")
        # Use the install name referenced by dyld, not the versioned build filename.
        add_custom_command(TARGET ${target} POST_BUILD
            COMMAND ${CMAKE_COMMAND} -E make_directory "$<TARGET_BUNDLE_DIR:${target}>/Frameworks"
            COMMAND ${CMAKE_COMMAND} -E copy_if_different "$<TARGET_FILE:${library}>"
                "$<TARGET_BUNDLE_DIR:${target}>/Frameworks/$<TARGET_SONAME_FILE_NAME:${library}>"
            VERBATIM)
    endforeach()
endfunction()

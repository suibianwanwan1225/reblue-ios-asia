# Shared between the app and the asset-free iPhoneOS link check.
function(reblue_ios_platform target)
    set(platform "${CMAKE_CURRENT_FUNCTION_LIST_DIR}/../src/platform")
    target_sources(${target} PRIVATE
        "${platform}/ios_documents.mm" "${platform}/ios_window.mm")
    # rex/platform/native_window.h includes rex/types.h (std::byteswap).
    set_target_properties(${target} PROPERTIES
        OBJCXX_STANDARD 23 OBJCXX_STANDARD_REQUIRED YES OBJCXX_EXTENSIONS OFF)
    target_compile_definitions(${target} PRIVATE REBLUE_PLATFORM_IOS=1 REBLUE_MVK)
    target_link_libraries(${target} PRIVATE SDL3::SDL3
        "-framework UIKit" "-framework Foundation" "-framework QuartzCore"
        "-framework Metal" "-framework GameController")
endfunction()

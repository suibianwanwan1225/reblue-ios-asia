cmake_minimum_required(VERSION 3.25)
project(reblue_tests LANGUAGES CXX)
enable_testing()

add_executable(loading_wheel unit/loading_wheel.cpp)
target_compile_features(loading_wheel PRIVATE cxx_std_20)
target_include_directories(loading_wheel PRIVATE ../src support)
add_test(NAME hud.loading_wheel_resize COMMAND loading_wheel)

add_executable(ios_storage unit/ios_storage.cpp)
target_compile_features(ios_storage PRIVATE cxx_std_20)
target_include_directories(ios_storage PRIVATE ../src)
if(MSVC)
    target_compile_options(ios_storage PRIVATE /utf-8)
endif()
foreach(case IN ITEMS writable blocked logs_unavailable missing incomplete complete)
    add_test(NAME storage.${case} COMMAND ios_storage "${case}")
endforeach()

add_test(NAME embed.resize COMMAND "${CMAKE_COMMAND}"
    "-DNINJA=${CMAKE_MAKE_PROGRAM}"
    -P "${CMAKE_CURRENT_SOURCE_DIR}/embedding/check_text_size.cmake")

find_package(Python3 3.9 QUIET COMPONENTS Interpreter)
if(Python3_Interpreter_FOUND)
    add_test(NAME package.app_icons COMMAND "${Python3_EXECUTABLE}" -B -X utf8
        "${CMAKE_CURRENT_SOURCE_DIR}/packaging/check_app_icons.py")
    add_test(NAME package.build_inputs COMMAND "${Python3_EXECUTABLE}" -B -X utf8
        "${CMAKE_CURRENT_SOURCE_DIR}/packaging/test_build_inputs.py")
else()
    message(STATUS "Skipping Windows input checks (Python 3.9+ unavailable)")
endif()

foreach(case IN ITEMS bundled external deferred conflict missing empty)
    add_test(NAME package.${case} COMMAND "${CMAKE_COMMAND}"
        "-DCASE=${case}" "-DNINJA=${CMAKE_MAKE_PROGRAM}"
        -P "${CMAKE_CURRENT_SOURCE_DIR}/packaging/check.cmake")
endforeach()

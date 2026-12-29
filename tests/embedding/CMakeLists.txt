cmake_minimum_required(VERSION 3.25)
project(embedded_text NONE)
include(../../cmake/embed.cmake)

reblue_embed_directory(
    ROOT "${CMAKE_CURRENT_BINARY_DIR}/catalog"
    HEADER "${CMAKE_CURRENT_BINARY_DIR}/embedded.h"
    SOURCES_VAR sources)
add_custom_target(translation ALL DEPENDS ${sources})

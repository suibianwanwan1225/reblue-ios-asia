# Runs the Xenos shader recompiler over INPUT_DIR at build time into OUTPUT_CPP.
# Defines reblue_shader_cache_gen, and reblue_shader_hlsl_dump for inspecting
# the intermediate HLSL.
function(reblue_shader_cache)
    cmake_parse_arguments(ARG "" "RECOMP_TARGET;INPUT_DIR;INCLUDE_FILE;OUTPUT_CPP" "" ${ARGN})
    foreach(arg RECOMP_TARGET INPUT_DIR INCLUDE_FILE OUTPUT_CPP)
        if(NOT ARG_${arg})
            message(FATAL_ERROR "reblue_shader_cache: missing ${arg}")
        endif()
    endforeach()

    cmake_path(GET ARG_OUTPUT_CPP PARENT_PATH output_dir)
    file(MAKE_DIRECTORY "${output_dir}")
    if(CMAKE_SYSTEM_NAME STREQUAL "iOS")
        configure_file("${REBLUE_IOS_INPUTS}/shader_cache.cpp" "${ARG_OUTPUT_CPP}" COPYONLY)
        set(SHADER_CPP "${ARG_OUTPUT_CPP}")
        set(HASH_LIST "${PROJECT_SOURCE_DIR}/tools/shader_cache/shader_hashes.csv")
        include("${CMAKE_CURRENT_FUNCTION_LIST_DIR}/verify_asia_shaders.cmake")
        add_custom_target(reblue_shader_cache_gen DEPENDS "${ARG_OUTPUT_CPP}")
        return()
    endif()

    file(GLOB_RECURSE shader_inputs CONFIGURE_DEPENDS
        "${ARG_INPUT_DIR}/*.vso" "${ARG_INPUT_DIR}/*.pso" "${ARG_INPUT_DIR}/*.xex")

    add_custom_command(
        OUTPUT "${ARG_OUTPUT_CPP}"
        COMMAND $<TARGET_FILE:${ARG_RECOMP_TARGET}>
                "${ARG_INPUT_DIR}" "${ARG_OUTPUT_CPP}" "${ARG_INCLUDE_FILE}"
        DEPENDS ${ARG_RECOMP_TARGET} "${ARG_INCLUDE_FILE}" ${shader_inputs}
        COMMENT "Recompiling Xenos shaders from ${ARG_INPUT_DIR}"
        USES_TERMINAL VERBATIM)
    set(cache_ready "${ARG_OUTPUT_CPP}")
    if(REBLUE_ASIA_ONLY)
        # XenosRecomp can succeed with zero shaders when only the XEX is present.
        set(cache_ready "${ARG_OUTPUT_CPP}.verified")
        set(check_script "${CMAKE_CURRENT_FUNCTION_LIST_DIR}/verify_asia_shaders.cmake")
        set(hash_list "${PROJECT_SOURCE_DIR}/tools/shader_cache/shader_hashes.csv")
        add_custom_command(
            OUTPUT "${cache_ready}"
            COMMAND ${CMAKE_COMMAND} "-DSHADER_CPP=${ARG_OUTPUT_CPP}"
                    "-DHASH_LIST=${hash_list}" -P "${check_script}"
            COMMAND ${CMAKE_COMMAND} -E touch "${cache_ready}"
            DEPENDS "${ARG_OUTPUT_CPP}" "${check_script}" "${hash_list}"
            VERBATIM)
    endif()
    add_custom_target(reblue_shader_cache_gen DEPENDS "${cache_ready}")

    set(REBLUE_HLSL_DUMP_DIR "${CMAKE_BINARY_DIR}/hlsl_dump" CACHE PATH
        "Directory reblue_shader_hlsl_dump writes recompiled HLSL into")
    add_custom_target(reblue_shader_hlsl_dump
        COMMAND ${CMAKE_COMMAND} -E make_directory "${REBLUE_HLSL_DUMP_DIR}"
        COMMAND $<TARGET_FILE:${ARG_RECOMP_TARGET}>
                "${ARG_INPUT_DIR}" "${output_dir}/shader_cache.hlsldump.cpp"
                "${ARG_INCLUDE_FILE}" "${REBLUE_HLSL_DUMP_DIR}"
        COMMENT "Dumping recompiled HLSL to ${REBLUE_HLSL_DUMP_DIR}"
        USES_TERMINAL VERBATIM)
    add_dependencies(reblue_shader_hlsl_dump ${ARG_RECOMP_TARGET})
endfunction()

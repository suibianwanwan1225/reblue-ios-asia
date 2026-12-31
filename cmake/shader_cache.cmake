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
        configure_file("${REBLUE_IOS_INPUTS}/shader_cache_ios.cpp" "${ARG_OUTPUT_CPP}" COPYONLY)
        set(SHADER_CPP "${ARG_OUTPUT_CPP}")
        set(HASH_LIST "${PROJECT_SOURCE_DIR}/tools/shader_cache/shader_hashes.csv")
        include("${CMAKE_CURRENT_FUNCTION_LIST_DIR}/verify_asia_shaders.cmake")
        add_custom_target(reblue_shader_cache_gen DEPENDS "${ARG_OUTPUT_CPP}")
        return()
    endif()

    file(GLOB_RECURSE shader_inputs CONFIGURE_DEPENDS
        "${ARG_INPUT_DIR}/*.vso" "${ARG_INPUT_DIR}/*.pso" "${ARG_INPUT_DIR}/*.xex")

    reblue_compile_shader_cache(reblue_shader_cache_gen "${ARG_RECOMP_TARGET}"
        "${ARG_INPUT_DIR}" "${ARG_INCLUDE_FILE}" "${ARG_OUTPUT_CPP}" ${shader_inputs})
    if(REBLUE_ASIA_ONLY AND REBLUE_VULKAN_TARGETS)
        set(ios_header "${output_dir}/shader_common_ios.h")
        set(script "${CMAKE_CURRENT_FUNCTION_LIST_DIR}/ios_shader_common.cmake")
        add_custom_command(OUTPUT "${ios_header}"
            COMMAND "${CMAKE_COMMAND}" "-DINPUT=${ARG_INCLUDE_FILE}" "-DOUTPUT=${ios_header}" -P "${script}"
            DEPENDS "${ARG_INCLUDE_FILE}" "${script}" VERBATIM)
        reblue_compile_shader_cache(reblue_ios_shader_cache_gen "${ARG_RECOMP_TARGET}"
            "${ARG_INPUT_DIR}" "${ios_header}" "${output_dir}/shader_cache_ios.cpp" ${shader_inputs})
    endif()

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

function(reblue_compile_shader_cache target compiler input_dir header output)
    add_custom_command(
        OUTPUT "${output}"
        COMMAND $<TARGET_FILE:${compiler}> "${input_dir}" "${output}" "${header}"
        DEPENDS ${compiler} "${header}" ${ARGN}
        COMMENT "Recompiling Xenos shaders into ${output}"
        USES_TERMINAL VERBATIM)
    set(cache_ready "${output}")
    if(REBLUE_ASIA_ONLY)
        # XenosRecomp can succeed with zero shaders when only the XEX is present.
        set(cache_ready "${output}.verified")
        set(check_script "${CMAKE_CURRENT_FUNCTION_LIST_DIR}/verify_asia_shaders.cmake")
        set(hash_list "${PROJECT_SOURCE_DIR}/tools/shader_cache/shader_hashes.csv")
        add_custom_command(
            OUTPUT "${cache_ready}"
            COMMAND ${CMAKE_COMMAND} "-DSHADER_CPP=${output}"
                    "-DHASH_LIST=${hash_list}" -P "${check_script}"
            COMMAND ${CMAKE_COMMAND} -E touch "${cache_ready}"
            DEPENDS "${output}" "${check_script}" "${hash_list}"
            VERBATIM)
    endif()
    add_custom_target(${target} DEPENDS "${cache_ready}")
endfunction()

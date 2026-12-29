cmake_minimum_required(VERSION 3.25)
execute_process(
    COMMAND "${CMAKE_COMMAND}" -G Ninja "-DCMAKE_MAKE_PROGRAM=${NINJA}"
            -S "${CMAKE_CURRENT_LIST_DIR}" -B "package-${CASE}" "-DCASE=${CASE}"
    RESULT_VARIABLE result OUTPUT_VARIABLE out ERROR_VARIABLE err)
if(CASE STREQUAL "conflict")
    if(result EQUAL 0 OR NOT err MATCHES "Deferred packaging cannot use external")
        message(FATAL_ERROR "Expected mutually exclusive modes: ${out} ${err}")
    endif()
elseif(CASE STREQUAL "missing" OR CASE STREQUAL "empty")
    if(result EQUAL 0 OR NOT err MATCHES "REBLUE_IOS_GAME_DIR: ${CASE} pack/packmem_tw[.]ipk")
        message(FATAL_ERROR "Expected a specific missing/empty TW error: ${out} ${err}")
    endif()
elseif(NOT result EQUAL 0)
    message(FATAL_ERROR "${out} ${err}")
endif()

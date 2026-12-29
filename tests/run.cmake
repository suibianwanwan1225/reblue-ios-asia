cmake_minimum_required(VERSION 3.25)

# The desktop suite is deliberately independent of the game SDK and assets.
set(build "${CMAKE_CURRENT_LIST_DIR}/../out/tests")
execute_process(COMMAND "${CMAKE_COMMAND}" -S "${CMAKE_CURRENT_LIST_DIR}" -B "${build}"
                -G Ninja -DCMAKE_BUILD_TYPE=Release COMMAND_ERROR_IS_FATAL ANY)
execute_process(COMMAND "${CMAKE_COMMAND}" --build "${build}" COMMAND_ERROR_IS_FATAL ANY)
execute_process(COMMAND "${CMAKE_CTEST_COMMAND}" --test-dir "${build}"
                --output-on-failure --no-tests=error COMMAND_ERROR_IS_FATAL ANY)

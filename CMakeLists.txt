cmake_minimum_required(VERSION 3.15...3.26)
project(vald3_decompress)

# Find required packages
find_package(Python 3.8 COMPONENTS Interpreter Development.Module REQUIRED)

# Try to import all Python components first, and if it fails, try again with
# Development.Module instead of Development
if(NOT Python_FOUND)
    find_package(Python 3.8 COMPONENTS Interpreter Development.Module REQUIRED)
endif()

# Import nanobind through CMake's find_package mechanism
find_package(nanobind CONFIG REQUIRED)

# Set C++ standard
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# Ensure we have the C compiler for the C source files
enable_language(C)

# Set C standard for the C files
set(CMAKE_C_STANDARD 99)

# Include directories
include_directories(${CMAKE_CURRENT_SOURCE_DIR}/src)

# Create the nanobind module
nanobind_add_module(
    # Target name
    vald3_decompress

    # Stable ABI for Python 3.12+
    STABLE_ABI

    # Source files
    src/vald3_decompress.cpp
    src/unkompress3.c
)

# Set compile definitions for the C code
target_compile_definitions(vald3_decompress PRIVATE
    # Add any necessary definitions for the original C code
)

# Set compile options
if(MSVC)
    target_compile_options(vald3_decompress PRIVATE /W3)
else()
    target_compile_options(vald3_decompress PRIVATE -Wall -Wextra)
    # For the C code, disable some warnings that might be common in older code
    target_compile_options(vald3_decompress PRIVATE
        $<$<COMPILE_LANGUAGE:C>:-Wno-unused-parameter -Wno-unused-variable>
    )
endif()

# Link libraries if needed (math library for older systems)
if(UNIX AND NOT APPLE)
    target_link_libraries(vald3_decompress PRIVATE m)
endif()

# Install the module
install(TARGETS vald3_decompress LIBRARY DESTINATION .)
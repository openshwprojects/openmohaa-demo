# Builds the asset tools that ship (unbuilt) in the OpenMoHAA source tree:
#   ommap     - MoHAA BSP compiler (q3map derivative, code/tools/ommap)
#   md5_2_skX - Doom3 md5mesh/md5anim -> MoHAA skd/skc/tik converter (code/tools/md5_2_skX)
# The engine sources are used as-is; only tiny stubs live in ./src.
cmake_minimum_required(VERSION 3.20)
project(openmohaa_asset_tools C)

# engine source tree: the openmohaa submodule next to tools/, or the parent
# folder when the kit sits inside an engine checkout
set(OPENMOHAA_SRC "" CACHE PATH "OpenMoHAA source tree (contains code/)")
if(NOT OPENMOHAA_SRC)
    if(EXISTS ${CMAKE_CURRENT_SOURCE_DIR}/../openmohaa/code)
        set(OPENMOHAA_SRC ${CMAKE_CURRENT_SOURCE_DIR}/../openmohaa)
    else()
        set(OPENMOHAA_SRC ${CMAKE_CURRENT_SOURCE_DIR}/../..)
    endif()
endif()
file(TO_CMAKE_PATH "${OPENMOHAA_SRC}" OPENMOHAA_SRC)
set(OM_CODE ${OPENMOHAA_SRC}/code)
if(NOT EXISTS ${OM_CODE}/tools/ommap/bsp.c)
    message(FATAL_ERROR "OpenMoHAA sources not found in ${OPENMOHAA_SRC} - run: git submodule update --init")
endif()
set(OMMAP ${OM_CODE}/tools/ommap)

add_compile_definitions(_CRT_SECURE_NO_WARNINGS _CRT_NONSTDC_NO_DEPRECATE)
if(MSVC)
    add_compile_options(/W1 /wd4996 /wd4244 /wd4305 /wd4018 /wd4133 /wd4047 /wd4024)
endif()

# ---------------------------------------------------------------- ommap
set(OMMAP_SOURCES
    ${OMMAP}/bsp.c ${OMMAP}/brush.c ${OMMAP}/brush_primit.c ${OMMAP}/facebsp.c
    ${OMMAP}/fog.c ${OMMAP}/leakfile.c ${OMMAP}/lightmaps.c ${OMMAP}/map.c
    ${OMMAP}/mesh.c ${OMMAP}/misc_model.c ${OMMAP}/nodraw.c ${OMMAP}/patch.c
    ${OMMAP}/portals.c ${OMMAP}/prtfile.c ${OMMAP}/shaders.c ${OMMAP}/surface.c
    ${OMMAP}/terrain.c ${OMMAP}/tjunction.c ${OMMAP}/tree.c ${OMMAP}/writebsp.c
    ${OMMAP}/light.c ${OMMAP}/light_trace.c ${OMMAP}/lightv.c ${OMMAP}/soundv.c
    ${OMMAP}/vis.c ${OMMAP}/visflow.c ${OMMAP}/glfile.c
    ${OMMAP}/common/aselib.c ${OMMAP}/common/bspfile.c ${OMMAP}/common/cmdlib.c
    ${OMMAP}/common/imagelib.c ${OMMAP}/common/mathlib.c
    ${OMMAP}/common/md4.c ${OMMAP}/common/mutex.c ${OMMAP}/common/polylib.c
    ${OMMAP}/common/scriplib.c ${OMMAP}/common/threads.c
    src/ommap_stubs.c
)
find_package(Python3 REQUIRED COMPONENTS Interpreter)
set(GEN_DIR ${CMAKE_CURRENT_BINARY_DIR}/generated)
file(MAKE_DIRECTORY ${GEN_DIR})
execute_process(COMMAND ${Python3_EXECUTABLE} -I ${CMAKE_CURRENT_SOURCE_DIR}/src/gen_ommap_qfiles.py
    ${OM_CODE}/qcommon/qfiles.h ${GEN_DIR}/mohbsp_qfiles.h COMMAND_ERROR_IS_FATAL ANY)

add_executable(ommap ${OMMAP_SOURCES})
target_include_directories(ommap PRIVATE ${OMMAP} ${OMMAP}/common ${OMMAP}/libs ${GEN_DIR}
    ${CMAKE_CURRENT_SOURCE_DIR}/src)
if(MSVC)
    target_compile_options(ommap PRIVATE /FI${CMAKE_CURRENT_SOURCE_DIR}/src/ommap_force.h)
else()
    target_compile_options(ommap PRIVATE -include ${CMAKE_CURRENT_SOURCE_DIR}/src/ommap_force.h)
endif()
if(WIN32)
    target_link_libraries(ommap PRIVATE user32 winmm)
endif()

if(MSVC)
    # q3map-derived code keeps large arrays on the stack
    target_link_options(ommap PRIVATE /STACK:67108864)
endif()

# ---------------------------------------------------------------- md5_2_skX
# Doom3 md5mesh/md5anim -> MoHAA skd/skc converter from the source tree.
# Its tiki_local.h no longer exists; src/md5shim provides the old structs.
set(MD5 ${OM_CODE}/tools/md5_2_skX)
add_executable(md5_2_skX
    ${MD5}/md5_2_skX.c ${MD5}/doom3md5model.c ${MD5}/loadtiki.c ${MD5}/misc_utils.c
    ${MD5}/writeobj.c ${MD5}/writeskl.c ${MD5}/writetiki.c
    ${OM_CODE}/qcommon/q_math.c ${OM_CODE}/qcommon/q_shared.c
)
target_include_directories(md5_2_skX PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/src/md5shim/inc/x ${OM_CODE}/qcommon)

# SPDX-FileCopyrightText: 2026 Espressif Systems (Shanghai) CO LTD
#
# SPDX-License-Identifier: Apache-2.0

set(MOSAIC_MAIN_DIR "${CMAKE_CURRENT_LIST_DIR}")
if(NOT CMAKE_BUILD_EARLY_EXPANSION)
    include("${MOSAIC_MAIN_DIR}/common/mosaic_app_modules.cmake")
    mosaic_collect_app_modules(
        "${MOSAIC_MAIN_DIR}"
        "${CMAKE_CURRENT_BINARY_DIR}")
endif()

idf_component_register(
    SRCS "mosaico_ui.c"
         "core/mosaic_camera.c"
         "core/mosaic_loader.c"
         "core/mosaic_esp_platform.c"
         "logic/mosaic_logic.c"
         "logic/mosaic_native_logic.c"
         "logic/mosaic_lua_logic.c"
         "runtime/mosaic_runtime.c"
         "common/mosaic_app_catalog.c"
         "common/mosaic_system_flow.c"
         "common/mosaic_app_shell.c"
         "common/mosaic_app_shell_titles.c"
         "common/mosaic_settings_model.c"
         "common/mosaic_top_notice.c"
         "common/wechat_binding_flow.c"
         "common/ai_create_controller.c"
         "common/ai_create_voice_port.c"
         "common/ai_create_session_history.c"
         "common/ai_create_voice_session.c"
         "common/mosaic_ai_create_runtime.c"
         "common/mosaic_qr_canvas.c"
         "common/qrcodegen/qrcodegen.c"
         ${MOSAIC_APP_MODULE_SOURCES}
    INCLUDE_DIRS "."
                 "include"
                 "core"
                 "common"
                 "common/qrcodegen"
                 "logic"
                 "runtime"
                 ${MOSAIC_APP_INCLUDE_DIRS}
                 "${CMAKE_CURRENT_BINARY_DIR}/generated"
    REQUIRES
        display_service
        audio_hub
        audio_playback
        esp_timer
        freertos
        espressif__esp_mmap_assets
        georgik__lua
        asr_service
        cap_im_ai_create
        claw_core
        claw_memory
        claw_manager
        app_registry
        cap_lua
        cjson
        bt
        nvs_flash
        espressif__esp_audio_codec
        espressif__esp_asrc
        mosaico_camera_service
        quirc
        weather_service
        esp_board_manager
        esp_driver_jpeg
        esp_driver_ppa
        settings
)

# Reserved preview buffers are supplied only by the hub's optional pool.
# The bridge uses the dynamic allocation path and has no pool dependency.
if(CONFIG_CAMERA_BUFFER_POOL_ENABLE)
    idf_component_optional_requires(PRIVATE camera_buffer_pool)
endif()

# Matter-controller/Thread-BR (matter_hub) and Matter-bridge
# (examples/matter_bridge) backends are mutually exclusive per consuming
# project. Each top-level CMakeLists.txt sets the relevant MOSAICO_UI_WITH_*
# CACHE variable before component processing; unset means "not needed".
# idf_component_optional_requires() (not a REQUIRES list inside
# idf_component_register()) is required here: REQUIRES must come out
# identical between ESP-IDF's early-expansion and full-build CMake passes,
# and a plain/CACHE variable set conditionally in the *consuming project's*
# top-level CMakeLists.txt is not reliably visible during early expansion,
# so a REQUIRES list built from it can silently differ between the two
# passes and corrupt the component dependency graph. This is the same
# pattern examples/matter_hub/main/CMakeLists.txt already uses for its own
# CONFIG-gated optional components.
if(CONFIG_CAMERA_BUFFER_POOL_ENABLE)
    idf_component_optional_requires(PRIVATE camera_buffer_pool)
endif()
if(MOSAICO_UI_WITH_MATTER_CONTROLLER)
    idf_component_optional_requires(PRIVATE local_fabric)
endif()
if(MOSAICO_UI_WITH_THREAD_BR)
    idf_component_optional_requires(PRIVATE thread_border_router)
endif()
if(MOSAICO_UI_WITH_MATTER_BRIDGE)
    idf_component_optional_requires(PRIVATE matter_bridge mosaico_matter_camera)
endif()

# Mosaic loads its dynamic CJK fallback from the read-only SYSTEM filesystem.
# Enable the optional esp-gsp FreeType provider without embedding another copy
# of the font in every application bundle.
gsp_enable_freetype()

if(NOT CMAKE_BUILD_EARLY_EXPANSION)
    target_compile_definitions(${COMPONENT_LIB} PRIVATE
        MOSAIC_HUB_QUICK_SETTINGS=${MOSAIC_HUB_QUICK_SETTINGS})
    if("ai_create" IN_LIST MOSAIC_APP_BUNDLE_NAMES)
        target_compile_definitions(${COMPONENT_LIB} PRIVATE MOSAICO_UI_WITH_CLAW=1)
    endif()
    if("xiaozhi" IN_LIST MOSAIC_APP_BUNDLE_NAMES)
        target_compile_definitions(${COMPONENT_LIB} PRIVATE MOSAICO_UI_WITH_XIAOZHI=1)
    endif()

    include("${MOSAIC_MAIN_DIR}/common/mosaic_scene_build.cmake")
    mosaic_setup_bundle_generation(
        "${MOSAIC_MAIN_DIR}"
        "${CMAKE_CURRENT_BINARY_DIR}"
        ${COMPONENT_LIB})

    set(UI_ASSETS_DIR "${CMAKE_CURRENT_BINARY_DIR}/ui_apps")
    set(UI_ASSET_FILES ${MOSAIC_LINKED_BUNDLES})
    list(APPEND UI_ASSET_FILES "${MOSAIC_FONT_CATALOG}")
    set(UI_ASSET_NAMES ${MOSAIC_APP_BUNDLE_NAMES})
    list(APPEND UI_ASSET_NAMES common-fonts)

    set(UI_STAGED_FILES)
    set(UI_STAGE_COMMANDS
        COMMAND ${CMAKE_COMMAND} -E make_directory "${UI_ASSETS_DIR}")
    list(LENGTH UI_ASSET_FILES UI_ASSET_COUNT)
    math(EXPR UI_ASSET_LAST "${UI_ASSET_COUNT} - 1")
    foreach(index RANGE ${UI_ASSET_LAST})
        list(GET UI_ASSET_FILES ${index} source)
        list(GET UI_ASSET_NAMES ${index} name)
        set(staged "${UI_ASSETS_DIR}/${name}.gspb")
        list(APPEND UI_STAGED_FILES "${staged}")
        list(APPEND UI_STAGE_COMMANDS
            COMMAND ${CMAKE_COMMAND} -E copy "${source}" "${staged}")
    endforeach()

    list(LENGTH MOSAIC_APP_LOGIC_FILES UI_LOGIC_ASSET_COUNT)
    if(UI_LOGIC_ASSET_COUNT GREATER 0)
        math(EXPR UI_LOGIC_ASSET_LAST "${UI_LOGIC_ASSET_COUNT} - 1")
        foreach(index RANGE ${UI_LOGIC_ASSET_LAST})
            list(GET MOSAIC_APP_LOGIC_FILES ${index} source)
            list(GET MOSAIC_APP_LOGIC_NAMES ${index} name)
            set(staged "${UI_ASSETS_DIR}/${name}.lua")
            list(APPEND UI_STAGED_FILES "${staged}")
            list(APPEND UI_STAGE_COMMANDS
                COMMAND ${CMAKE_COMMAND} -E copy "${source}" "${staged}")
        endforeach()
    endif()

    add_custom_command(
        OUTPUT ${UI_STAGED_FILES}
        ${UI_STAGE_COMMANDS}
        # Concrete file dependencies make Ninja restage a bundle whenever
        # scene generation changes it.  A target-only dependency orders the
        # steps but can leave an older file in ui_apps.
        DEPENDS mosaico_ui_bundles ${UI_ASSET_FILES} ${MOSAIC_APP_LOGIC_FILES}
        COMMENT "mosaic: staging ui_apps partition assets"
        VERBATIM)

    add_custom_target(mosaico_ui_stage_assets DEPENDS ${UI_STAGED_FILES})
    add_dependencies(${COMPONENT_LIB} mosaico_ui_stage_assets)

    # spiffs_create_partition_assets uses file(GLOB_RECURSE ... CONFIGURE_DEPENDS)
    # on UI_ASSETS_DIR at configure time. Keep its directory listing matched to
    # UI_STAGED_FILES upfront to prevent packing stale bundles.
    file(MAKE_DIRECTORY "${UI_ASSETS_DIR}")
    file(GLOB _existing_ui_assets "${UI_ASSETS_DIR}/*")
    foreach(_existing_asset IN LISTS _existing_ui_assets)
        if(NOT _existing_asset IN_LIST UI_STAGED_FILES)
            file(REMOVE_RECURSE "${_existing_asset}")
        endif()
    endforeach()

    spiffs_create_partition_assets(
        ui_apps
        "${UI_ASSETS_DIR}"
        FLASH_IN_PROJECT
        MMAP_FILE_SUPPORT_FORMAT ".gspb,.lua"
        MMAP_FILE_ALIGNMENT 64
        IMPORT_INC_PATH "${CMAKE_CURRENT_BINARY_DIR}"
        DEPENDS mosaico_ui_stage_assets
    )
endif()

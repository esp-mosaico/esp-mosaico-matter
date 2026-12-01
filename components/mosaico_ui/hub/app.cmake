set(MOSAIC_APP_NAME mosaic-hub)
set(MOSAIC_APP_MODULE_SOURCE mosaic_hub_app.c)
set(MOSAIC_APP_MODULE_SYMBOL mosaic_hub_app)
set(MOSAIC_APP_BUNDLE generated/hub_480.gspb)
set(MOSAIC_APP_SCENE_DIR scene)
set(MOSAIC_APP_SCENE_JSON scene/mosaic_hub_480.json)
set(MOSAIC_APP_GENERATOR scene/gen_scenes.py)
set(MOSAIC_APP_SCENE_SOURCES
    scene/quick_settings.py
    ../common/assets/icons/thread.png)
set(MOSAIC_APP_GENERATED_HEADERS
    mosaic_hub_binds.h
    mosaic_hub_actions.h
    mosaic_hub_objects.h
    mosaic_hub_templates.h
    mosaic_hub_quick_layout.h)
if(MOSAIC_HUB_QUICK_SETTINGS)
    list(APPEND MOSAIC_APP_SCENE_SOURCES
        ../common/assets/control_center/slot_inserted.png)
    set(MOSAIC_APP_TICK_MS 200)
endif()

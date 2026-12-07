# SPDX-License-Identifier: Apache-2.0
idf_component_register(SRCS "bridge_environment.c"
    INCLUDE_DIRS "include"
    PRIV_REQUIRES esp_event esp_netif weather_service wifi_manager)

function(bridge_environment_configure_weather)
    # Adapt only weather_service's network observer, leaving Wi-Fi ownership
    # with Matter. No upstream sources or other wifi_manager consumers change.
    idf_component_get_property(weather_lib weather_service COMPONENT_LIB)
    target_compile_definitions(${weather_lib} PRIVATE
        wifi_manager_register_event_callback=bridge_weather_register_event_callback
        wifi_manager_unregister_event_callback=bridge_weather_unregister_event_callback)
endfunction()

if(CONFIG_APP_CLAW_MOSAIC_GSP_ENABLE)
    # Apply after project() has created all component targets.
    cmake_language(DEFER DIRECTORY "${CMAKE_SOURCE_DIR}"
        CALL bridge_environment_configure_weather)
endif()

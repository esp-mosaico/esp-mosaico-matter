/* SPDX-License-Identifier: Apache-2.0 */
#include "bridge_environment.h"

#include <stdlib.h>
#include <time.h>
#include "esp_check.h"
#include "esp_event.h"
#include "esp_log.h"
#include "esp_netif.h"
#include "esp_netif_sntp.h"
#include "weather_service.h"
#include "wifi_manager.h"

static const char *TAG = "bridge_environment";
static wifi_manager_event_cb_t s_weather_callback;
static void *s_weather_context;
static esp_event_handler_instance_t s_wifi_handler;
static esp_event_handler_instance_t s_ip_handler;
static esp_event_handler_instance_t s_initial_handler;
ESP_EVENT_DEFINE_BASE(BRIDGE_ENVIRONMENT_EVENT);

static void publish_network(bool connected)
{
    if (s_weather_callback != NULL) {
        const wifi_manager_event_t event = { .sta_connected = connected };
        s_weather_callback(&event, s_weather_context);
    }
}

static void start_time_sync(void)
{
#if !CONFIG_APP_CLAW_CAP_SYSTEM
    esp_err_t err = esp_netif_sntp_start();
    if (err != ESP_OK) ESP_LOGW(TAG, "Start time sync: %s", esp_err_to_name(err));
#endif
}

static void network_event(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    (void)arg;
    if (base == BRIDGE_ENVIRONMENT_EVENT) {
        esp_netif_t *netif = esp_netif_get_handle_from_ifkey("WIFI_STA_DEF");
        esp_netif_ip_info_t ip = {0};
        const bool connected = netif && esp_netif_is_netif_up(netif) &&
            esp_netif_get_ip_info(netif, &ip) == ESP_OK && ip.ip.addr;
        if (connected) start_time_sync();
        publish_network(connected);
    } else if (base == IP_EVENT && id == IP_EVENT_STA_GOT_IP) {
        const ip_event_got_ip_t *event = data;
        if (event->esp_netif != esp_netif_get_handle_from_ifkey("WIFI_STA_DEF")) return;
        start_time_sync();
        publish_network(true);
    } else if ((base == WIFI_EVENT && id == WIFI_EVENT_STA_DISCONNECTED) ||
               (base == IP_EVENT && id == IP_EVENT_STA_LOST_IP)) {
        publish_network(false);
    }
}

/* Used only by weather_service; the bridge never starts CLAW's Wi-Fi manager.
 * All notifications, including the initial snapshot, run on the event loop.
 * Unregistering the handlers waits for in-flight callbacks to finish. */
esp_err_t bridge_weather_register_event_callback(wifi_manager_event_cb_t callback, void *ctx)
{
    if (callback == NULL) return ESP_ERR_INVALID_ARG;
    if (s_weather_callback != NULL) return ESP_ERR_INVALID_STATE;
    s_weather_callback = callback;
    s_weather_context = ctx;
    esp_err_t err = esp_event_handler_instance_register(
        WIFI_EVENT, WIFI_EVENT_STA_DISCONNECTED, network_event, NULL, &s_wifi_handler);
    if (err != ESP_OK) goto fail;
    err = esp_event_handler_instance_register(
        IP_EVENT, ESP_EVENT_ANY_ID, network_event, NULL, &s_ip_handler);
    if (err != ESP_OK) {
        esp_event_handler_instance_unregister(WIFI_EVENT, WIFI_EVENT_STA_DISCONNECTED, s_wifi_handler);
        goto fail;
    }
    err = esp_event_handler_instance_register(
        BRIDGE_ENVIRONMENT_EVENT, 0, network_event, NULL, &s_initial_handler);
    if (err == ESP_OK) {
        err = esp_event_post(BRIDGE_ENVIRONMENT_EVENT, 0, NULL, 0, portMAX_DELAY);
        if (err != ESP_OK) {
            esp_event_handler_instance_unregister(BRIDGE_ENVIRONMENT_EVENT, 0, s_initial_handler);
        }
    }
    if (err != ESP_OK) {
        esp_event_handler_instance_unregister(IP_EVENT, ESP_EVENT_ANY_ID, s_ip_handler);
        esp_event_handler_instance_unregister(WIFI_EVENT, WIFI_EVENT_STA_DISCONNECTED, s_wifi_handler);
        goto fail;
    }
    return ESP_OK;
fail:
    s_weather_callback = NULL;
    s_weather_context = NULL;
    return err;
}

esp_err_t bridge_weather_unregister_event_callback(wifi_manager_event_cb_t callback, void *ctx)
{
    if (callback != s_weather_callback || ctx != s_weather_context) return ESP_ERR_INVALID_ARG;
    ESP_RETURN_ON_ERROR(esp_event_handler_instance_unregister(
        BRIDGE_ENVIRONMENT_EVENT, 0, s_initial_handler), TAG, "Unregister initial observer");
    ESP_RETURN_ON_ERROR(esp_event_handler_instance_unregister(
        IP_EVENT, ESP_EVENT_ANY_ID, s_ip_handler), TAG, "Unregister IP observer");
    ESP_RETURN_ON_ERROR(esp_event_handler_instance_unregister(
        WIFI_EVENT, WIFI_EVENT_STA_DISCONNECTED, s_wifi_handler), TAG, "Unregister Wi-Fi observer");
    s_weather_callback = NULL;
    s_weather_context = NULL;
    return ESP_OK;
}

#if !CONFIG_APP_CLAW_CAP_SYSTEM
static void time_synced(struct timeval *tv)
{
    (void)tv;
    ESP_LOGI(TAG, "System time synchronized");
}
#endif

esp_err_t bridge_environment_start(const char *timezone)
{
    const char *tz = timezone && timezone[0] ? timezone : "CST-8";
    ESP_RETURN_ON_FALSE(setenv("TZ", tz, 1) == 0, ESP_FAIL, TAG, "Set timezone");
    tzset();
#if !CONFIG_APP_CLAW_CAP_SYSTEM
#if CONFIG_LWIP_SNTP_MAX_SERVERS > 1
    esp_sntp_config_t sntp = ESP_NETIF_SNTP_DEFAULT_CONFIG_MULTIPLE(
        2, ESP_SNTP_SERVER_LIST("pool.ntp.org", "time.windows.com"));
#else
    esp_sntp_config_t sntp = ESP_NETIF_SNTP_DEFAULT_CONFIG("pool.ntp.org");
#endif
    sntp.start = false;
    sntp.wait_for_sync = false;
    sntp.sync_cb = time_synced;
    ESP_RETURN_ON_ERROR(esp_netif_sntp_init(&sntp), TAG, "Initialize SNTP");
#endif
    const weather_service_config_t weather = {
        .user_agent = "esp-mosaico-matter/0.1 https://github.com/esp-mosaico/esp-mosaico-matter",
        .refresh_interval_ms = 60U * 60U * 1000U,
        .stale_after_ms = 6U * 60U * 60U * 1000U,
    };
    ESP_RETURN_ON_ERROR(weather_service_init(&weather), TAG, "Initialize weather");
    ESP_RETURN_ON_ERROR(weather_service_start(), TAG, "Start weather");
    ESP_LOGI(TAG, "Time and weather services started (TZ=%s)", tz);
    return ESP_OK;
}

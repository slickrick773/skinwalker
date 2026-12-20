// Desk stand-in for the ESP-IDF Wi-Fi driver, only what src/wifi_fixture.h calls. Its rules
// for a soft AP's channel follow what the pinned driver (libnet80211 and libesp_wifi, ESP-IDF
// 5.5.5 for the C5) was read to do: band mode AUTO by default, country "01" (2.4 GHz 1 to 11,
// 5 GHz mask 0x1FE) until set, "US" from its regulatory table (1 to 11; 36 to 64, 100 to 144,
// 149 to 165, 173 to 177), radar channels 52 to 144 refused to an AP, and esp_wifi_set_config
// refusing a channel outside them with ESP_ERR_INVALID_ARG.
#pragma once
#include <cstdint>
#include <cstring>
#include "esp_timer.h"

typedef int esp_err_t;
#define ESP_OK 0
#define ESP_ERR_INVALID_ARG 0x102
#define ESP_ERR_INVALID_STATE 0x103
#define ESP_ERR_INVALID_MAC 0x10B
#define ESP_ERR_WIFI_NOT_STARTED 0x3002

typedef enum { WIFI_MODE_NULL, WIFI_MODE_STA, WIFI_MODE_AP } wifi_mode_t;
typedef enum { WIFI_IF_STA, WIFI_IF_AP } wifi_interface_t;
typedef enum { WIFI_STORAGE_FLASH, WIFI_STORAGE_RAM } wifi_storage_t;
typedef enum { WIFI_SECOND_CHAN_NONE } wifi_second_chan_t;
typedef enum { WIFI_AUTH_OPEN, WIFI_AUTH_WPA2_PSK = 3 } wifi_auth_mode_t;
typedef enum { WIFI_BAND_MODE_2G_ONLY = 1, WIFI_BAND_MODE_5G_ONLY = 2, WIFI_BAND_MODE_AUTO = 3 } wifi_band_mode_t;
typedef struct { char cc[3]; uint8_t schan, nchan; int8_t max_tx_power; int policy; uint32_t wifi_5g_channel_mask; } wifi_country_t;
typedef struct { int nvs_enable; } wifi_init_config_t;
#define WIFI_INIT_CONFIG_DEFAULT() wifi_init_config_t{1}
typedef union { struct { uint8_t ssid[32]; uint8_t password[64]; uint8_t ssid_len, channel; wifi_auth_mode_t authmode;
                         uint8_t ssid_hidden, max_connection; uint16_t beacon_interval; } ap; } wifi_config_t;

namespace shim {
inline wifi_band_mode_t band = WIFI_BAND_MODE_AUTO;
inline wifi_country_t country{{'0', '1', ' '}, 1, 11, 20, 0, 0x1FE};
inline bool started = false, refuseStop = false, wrongChannel = false;
inline uint8_t channel = 1, mac[6]{};
inline int starts = 0, stops = 0, configs = 0, countrySets = 0;
inline uint32_t mask5(unsigned first, unsigned last) {
    uint32_t m = 0;
    for (unsigned c = first; c <= last; c += 4)
        m |= 1u << (c <= 64 ? (c - 36) / 4 + 1 : c <= 144 ? (c - 100) / 4 + 9 : (c - 149) / 4 + 21);
    return m;
}
inline esp_err_t failStart = ESP_OK;
inline bool dfs(unsigned c) { return c >= 52 && c <= 144; }
inline bool allowed(unsigned c) {
    if (c <= 14) return (band & 1) && c >= country.schan && c < unsigned(country.schan + country.nchan);
    if (!(band & 2) || dfs(c)) return false;
    const unsigned bit = c <= 64 ? (c - 36) / 4 + 1 : c <= 144 ? (c - 100) / 4 + 9 : (c - 149) / 4 + 21;
    return (country.wifi_5g_channel_mask >> bit) & 1;
}
}
inline esp_err_t esp_wifi_init(const wifi_init_config_t*) { return ESP_OK; }
inline esp_err_t esp_wifi_set_storage(wifi_storage_t) { return ESP_OK; }
inline esp_err_t esp_wifi_set_mode(wifi_mode_t) { return ESP_OK; }
inline esp_err_t esp_wifi_set_mac(wifi_interface_t, const uint8_t* m) { memcpy(shim::mac, m, 6); return ESP_OK; }
inline esp_err_t esp_wifi_get_mac(wifi_interface_t, uint8_t* m) { memcpy(m, shim::mac, 6); return ESP_OK; }
inline esp_err_t esp_wifi_set_config(wifi_interface_t, wifi_config_t* c) {
    ++shim::configs;
    if (!shim::allowed(c->ap.channel)) return ESP_ERR_INVALID_ARG;
    shim::channel = c->ap.channel;
    return ESP_OK;
}
inline esp_err_t esp_wifi_start() {
    if (shim::failStart) return shim::failStart;
    ++shim::starts; shim::started = true; return ESP_OK;
}
inline esp_err_t esp_wifi_stop() {
    if (shim::refuseStop) return ESP_ERR_INVALID_STATE;
    if (!shim::started) return ESP_ERR_WIFI_NOT_STARTED;
    ++shim::stops; shim::started = false; return ESP_OK;
}
inline esp_err_t esp_wifi_get_channel(uint8_t* c, wifi_second_chan_t* s) {
    *c = shim::wrongChannel ? 1 : shim::channel; *s = WIFI_SECOND_CHAN_NONE; return ESP_OK;
}
inline esp_err_t esp_wifi_get_band_mode(wifi_band_mode_t* b) { *b = shim::band; return ESP_OK; }
inline esp_err_t esp_wifi_get_country(wifi_country_t* c) { *c = shim::country; return ESP_OK; }
inline esp_err_t esp_wifi_set_country_code(const char* cc, bool) {
    ++shim::countrySets;
    if (strcmp(cc, "US")) return ESP_ERR_INVALID_ARG;   // Only what the handheld sets.
    shim::country = {{'U', 'S', ' '}, 1, 11, 20, 1,
                     shim::mask5(36, 64) | shim::mask5(100, 144) | shim::mask5(149, 165) | shim::mask5(173, 177)};
    return ESP_OK;
}
// For a device that asks: the channel a started station is put on, and the last frame it sent.
namespace shim { inline uint8_t frame[256]{}; inline int frameSize = 0, frames = 0; inline esp_err_t failSend = ESP_OK; }
inline esp_err_t esp_wifi_set_channel(uint8_t c, wifi_second_chan_t) {
    if (!shim::started) return ESP_ERR_WIFI_NOT_STARTED;
    shim::channel = c; return ESP_OK;
}
inline esp_err_t esp_wifi_80211_tx(wifi_interface_t side, const void* frame, int size, bool) {
    if (shim::failSend) return shim::failSend;
    if (!shim::started || side != WIFI_IF_STA || size < 24 || size > 256) return ESP_ERR_INVALID_ARG;
    memcpy(shim::frame, frame, size); shim::frameSize = size; ++shim::frames; return ESP_OK;
}

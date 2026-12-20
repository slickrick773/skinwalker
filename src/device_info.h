// Part of main.cpp's single translation unit: included once from there, in order, after
// the includes and globals it uses. Moved out of main.cpp unchanged.
// Board facts for the header and the status page: battery, power, memory, uptime, version;
// the key click and run tokens.
#pragma once
#include "version.h"

// Negative readings distinguish USB power from an unavailable gauge.
static int batteryReading() {
    using namespace WsC5_35::Battery;
    if (!present()) return -1;
    refresh();
    const int level = percent();
    if (batteryConnected() && level >= 0 && level <= 100) return level;
    return vbusPresent() ? -2 : -1;
}

static const char* firmwareVersion() {
    static char version[16]{};
    const auto* digest = esp_app_get_description()->app_elf_sha256;
    snprintf(version, sizeof version, SKINWALKER_VERSION "-%02X%02X", digest[0], digest[1]);
    return version;
}
static unsigned freeMemoryKb() { return heap_caps_get_free_size(MALLOC_CAP_INTERNAL) / 1024; }
static uint64_t uptimeSeconds() { return esp_timer_get_time() / 1000000; }
static const char* powerState() {
    using namespace WsC5_35::Battery;
    if (!present()) return "UNKNOWN";
    if (batteryConnected() && charging()) return "CHARGING";
    if (vbusPresent()) return "USB";
    return batteryConnected() ? "BATTERY" : "NO INPUT";
}
static bool batteryCharging() {
    using namespace WsC5_35::Battery;
    return present() && batteryConnected() && charging();
}
static const char* batteryState(int level, const char* percent) {
    using namespace WsC5_35::Battery;
    if (level >= 0) return percent;
    return present() && !batteryConnected() ? "NO CELL" : "NO READING";
}
static bool audioReady;
static void clickSound(unsigned volume) {
    if (audioReady && volume)
        platform::esp32c5::ToneOut::play(core::clickTone, volume);
}
static uint32_t newRunToken() {
    uint32_t token;
    do { token = esp_random(); } while (!token);
    return token;
}

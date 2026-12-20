// Bounded active scans for synthetic bench SSIDs. No connection or result collection.
#include <Arduino.h>
#include <esp_event.h>
#include <esp_netif.h>
#include <esp_wifi.h>

struct Fixture {
    char command;
    uint8_t ordinal;
    char ssid[32];
};
static Fixture fixtures[] = {
    {'w', 13, ""},
    {'p', 1, "Pineapple_SYNTH"}, {'n', 2, "PineapplX_SYNTH"},
    {'f', 3, "Flock-SYNTH"}, {'g', 4, "FlocX-SYNTH"},
    {'2', 5, "AB2-SYNTH"}, {'b', 6, "AB2XSYNTH"},
    {'3', 7, "AB3-SYNTH"}, {'c', 8, "AB3XSYNTH"},
    {'4', 9, "AB4-SYNTH"}, {'d', 10, "AB4XSYNTH"},
    {'a', 11, "AXON-SYNTH"}, {'x', 12, "AXONXSYNTH"},
};
static bool ready, running, stopping;
static Fixture* activeFixture;
static uint32_t began, lastScan, lastReport;
static unsigned accepted, rejected;

static void stop() {
    stopping = true;
    esp_wifi_scan_stop();
    esp_wifi_clear_ap_list();
    const auto rc = esp_wifi_stop();
    if (rc == ESP_OK || rc == ESP_ERR_WIFI_NOT_STARTED) {
        running = stopping = false;
    }
}

static void start(Fixture& fixture) {
    if (!ready || running || stopping) return;
    uint8_t address[] = {2, 0, 0, 0x59, 1, fixture.ordinal};
    if (esp_wifi_set_mac(WIFI_IF_STA, address) != ESP_OK || esp_wifi_start() != ESP_OK) {
        Serial.println("PROBE,start_failed=1");
        stop();
        return;
    }
    activeFixture = &fixture;
    accepted = rejected = 0;
    began = millis();
    lastScan = began - 1000;
    running = true;
}

void setup() {
    Serial.begin(115200);
    Serial.setTxTimeoutMs(0);
    auto net = esp_netif_init();
    auto events = esp_event_loop_create_default();
    if ((net != ESP_OK && net != ESP_ERR_INVALID_STATE) ||
        (events != ESP_OK && events != ESP_ERR_INVALID_STATE)) return;
    if (!esp_netif_create_default_wifi_sta()) return;
    wifi_init_config_t init = WIFI_INIT_CONFIG_DEFAULT();
    init.nvs_enable = 0;
    ready = esp_wifi_init(&init) == ESP_OK &&
            esp_wifi_set_storage(WIFI_STORAGE_RAM) == ESP_OK &&
            esp_wifi_set_mode(WIFI_MODE_STA) == ESP_OK;
}

void loop() {
    const int command = Serial.read();
    if (command == '0' && running) stop();
    for (auto& fixture : fixtures) {
        if (command == fixture.command) start(fixture);
    }
    const uint32_t now = millis();
    if (stopping || (running && now - began >= 30000)) stop();
    if (running && !stopping && now - lastScan >= 1000) {
        lastScan = now;
        esp_wifi_clear_ap_list();
        wifi_scan_config_t scan{};
        scan.ssid = activeFixture->ssid[0] ? reinterpret_cast<uint8_t*>(activeFixture->ssid) : nullptr;
        scan.channel = 1;
        scan.scan_type = WIFI_SCAN_TYPE_ACTIVE;
        scan.scan_time.active.min = 30;
        scan.scan_time.active.max = 60;
        if (esp_wifi_scan_start(&scan, false) == ESP_OK) ++accepted;
        else ++rejected;
    }
    if (now - lastReport >= 500) {
        lastReport = now;
        Serial.printf("PROBE,ready=%u,live=%u,stopping=%u,accepted=%u,rejected=%u\n",
                      unsigned(ready), unsigned(running), unsigned(stopping), accepted, rejected);
    }
    delay(2);
}

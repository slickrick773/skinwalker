// Independent witness for the unattended rule bench (bench/rules). A XIAO ESP32-C5 that
// listens on one Wi-Fi channel (1 from start) for beacons and, at the same time, for BLE
// advertisements, and counts, per case in cases.h (generated from RULES.csv), the frames that
// came from the case's address: `good` when the frame also satisfies the rule's evidence,
// `bad` when not. It never transmits a fixture and keeps no names or addresses but the
// cases'. Over USB it answers '?' with WREADY,<wifi ok>,<ble ok>,<channel> then
// W,<case>,<good>,<bad> per case heard, then WEND; and "C<channel>" with a newline moves
// Wi-Fi listening to that channel (2.4 or 5 GHz) and answers WCHANNEL,<channel>,<ok>.
// Counts only.
#include <Arduino.h>
#include <BLEDevice.h>
#include <host/ble_gap.h>
#include <host/ble_hs.h>
#include <WiFi.h>
#include <esp_wifi.h>
#include <atomic>
#include <cstring>
#include "witness_match.h"

static std::atomic<uint32_t> good[caseCount], bad[caseCount];
static bool wifiReady, bleStarted;
static std::atomic<uint8_t> listening{0};   // The channel listened on; 0 until set.
static witness::Input input;

static void observe(void* data, wifi_promiscuous_pkt_type_t type) {
    if (type != WIFI_PKT_MGMT) return;
    const auto* packet = static_cast<wifi_promiscuous_pkt_t*>(data);
    if (packet->rx_ctrl.channel != listening.load()) return;
    bool ok = false;
    const int n = witness::beacon(packet->payload, packet->rx_ctrl.sig_len, ok);
    if (n >= 0) ++(ok ? good : bad)[n];
}

// From the NimBLE host's own discovery: no result list is kept, so a busy room grows nothing.
static int discovered(ble_gap_event* event, void*) {
    if (event->type != BLE_GAP_EVENT_DISC) return 0;
    const auto& d = event->disc;
    uint8_t address[6];
    for (int i = 0; i < 6; ++i) address[i] = d.addr.val[5 - i];   // Most significant byte first.
    bool ok = false;
    const int n = witness::advertisement(address, d.data, d.length_data, ok);
    if (n >= 0) ++(ok ? good : bad)[n];
    return 0;
}
// Passive: the witness sends no scan requests. Half of each 100 ms on Bluetooth, the rest left to Wi-Fi.
static bool scanBle() {
    ble_gap_disc_params params{};
    params.itvl = 160;
    params.window = 80;
    params.passive = 1;
    params.filter_duplicates = 0;
    return ble_gap_disc(BLE_OWN_ADDR_PUBLIC, BLE_HS_FOREVER, &params, discovered, nullptr) == 0;
}

// One band at a time, the one the channel is in, so the radio stays on it.
static bool listenOn(unsigned channel) {
    if (!witness::listenChannel(channel)) return false;
    const auto band = channel <= 14 ? WIFI_BAND_MODE_2G_ONLY : WIFI_BAND_MODE_5G_ONLY;
    uint8_t now = 0;
    wifi_second_chan_t second;
    const bool ok = esp_wifi_set_band_mode(band) == ESP_OK &&
                    esp_wifi_set_channel(channel, WIFI_SECOND_CHAN_NONE) == ESP_OK &&
                    esp_wifi_get_channel(&now, &second) == ESP_OK && now == channel;
    listening.store(ok ? channel : 0);
    return ok;
}

void setup() {
    Serial.begin(115200);
    WiFi.persistent(false);
    wifi_promiscuous_filter_t filter{};
    filter.filter_mask = WIFI_PROMIS_FILTER_MASK_MGMT;
    wifiReady = WiFi.mode(WIFI_STA) && listenOn(1) &&
                esp_wifi_set_promiscuous_filter(&filter) == ESP_OK &&
                esp_wifi_set_promiscuous_rx_cb(observe) == ESP_OK && esp_wifi_set_promiscuous(true) == ESP_OK;
    bleStarted = BLEDevice::init("");
    if (bleStarted) scanBle();
}

void loop() {
    unsigned channel = 0;
    const char asked = Serial.available() ? input.feed(Serial.read(), channel) : 0;
    if (asked == 'C') {
        const bool ok = wifiReady && listenOn(channel);
        Serial.printf("WCHANNEL,%u,%d\n", channel, ok);
    } else if (asked == '?') {
        Serial.printf("WREADY,%d,%d,%u\n", wifiReady && listening.load(), bleStarted && ble_gap_disc_active(), listening.load());
        for (unsigned i = 0; i < caseCount; ++i) {
            const uint32_t g = good[i].load(), b = bad[i].load();
            if (g || b) Serial.printf("W,%u,%lu,%lu\n", i, static_cast<unsigned long>(g), static_cast<unsigned long>(b));
        }
        Serial.println("WEND");
    }
    // A scan the stack ended (a host reset) is started again.
    if (bleStarted && !ble_gap_disc_active()) scanBle();
    delay(5);
}

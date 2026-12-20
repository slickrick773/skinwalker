#include <Arduino.h>
#include <WiFi.h>
#include <esp_wifi.h>
#include <atomic>

static std::atomic<unsigned> selected{0}, captured{0};
static constexpr unsigned fleetControl = 16;
static constexpr unsigned wildcardProbe = 17;
static void observe(void *data, wifi_promiscuous_pkt_type_t kind) {
    if (kind != WIFI_PKT_MGMT) return;
    const auto *packet = static_cast<const wifi_promiscuous_pkt_t *>(data);
    const auto *frame = packet->payload;
    const unsigned mode = selected.load();
    unsigned channel = mode == wildcardProbe ? 1 : mode == fleetControl ? 6 : mode;
    if (!channel || packet->rx_ctrl.channel != channel || packet->rx_ctrl.sig_len < (mode == wildcardProbe ? 30 : 36)) return;
    if (mode == wildcardProbe) {
        constexpr uint8_t sender[] = {2, 0, 0, 0x59, 1, 13};
        if ((frame[0] & 0xfc) != 0x40 || memcmp(frame + 10, sender, sizeof sender)) return;
        size_t end = packet->rx_ctrl.sig_len - 4;
        for (size_t i = 24; i + 2 <= end;) {
            size_t size = frame[i + 1];
            if (i + 2 + size > end) return;
            if (frame[i] == 0) {
                if (!size) captured.fetch_add(1);
                return;
            }
            i += 2 + size;
        }
        return;
    }
    if (mode == fleetControl) {
        static constexpr uint8_t source[] = {2, 0, 0, 0x50, 0, 'k'};
        static constexpr char ssid[] = "Cradlepoint SYNTH";
        // The SSID information element comes first in the fixture's beacon.
        if (packet->rx_ctrl.sig_len >= 38 + sizeof(ssid) - 1 + 4 &&
            frame[0] == 0x80 && !memcmp(frame + 10, source, sizeof(source)) &&
            !memcmp(frame + 16, source, sizeof(source)) && frame[36] == 0 &&
            frame[37] == sizeof(ssid) - 1 && !memcmp(frame + 38, ssid, sizeof(ssid) - 1))
            captured.fetch_add(1);
        return;
    }
    const uint8_t prefix[] = {2, 0, 0, uint8_t(channel == 6 ? 0x41 : 0x42), 0};
    if (frame[0] == 0x80 && !memcmp(frame + 16, prefix, sizeof(prefix)) &&
        !memcmp(frame + 10, frame + 16, 6) && frame[21] < 20)
        captured.fetch_or(1u << frame[21]);
}
static bool ready;
void setup() {
    Serial.begin(115200);
    Serial.setTxTimeoutMs(0);
    WiFi.persistent(false);
    wifi_promiscuous_filter_t filter{};
    filter.filter_mask = WIFI_PROMIS_FILTER_MASK_MGMT;
    ready = WiFi.mode(WIFI_STA) && esp_wifi_set_band_mode(WIFI_BAND_MODE_2G_ONLY) == ESP_OK &&
            esp_wifi_set_promiscuous_filter(&filter) == ESP_OK &&
            esp_wifi_set_promiscuous_rx_cb(observe) == ESP_OK;
}
void loop() {
    int command = Serial.read();
    if (command == '0' || command == '6' || command == '9' || command == 'k' || command == 'w') {
        selected.store(0);
        ready = ready && esp_wifi_set_promiscuous(false) == ESP_OK;
        captured.store(0);
        if (ready && command != '0') {
            uint8_t channel = command == 'w' ? 1 : command == 'k' ? 6 : command - '0', actual = 0;
            wifi_second_chan_t secondary;
            ready = esp_wifi_set_channel(channel, WIFI_SECOND_CHAN_NONE) == ESP_OK &&
                    esp_wifi_get_channel(&actual, &secondary) == ESP_OK && actual == channel &&
                    esp_wifi_set_promiscuous(true) == ESP_OK;
            if (ready) selected.store(command == 'w' ? wildcardProbe : command == 'k' ? fleetControl : channel);
        }
    }
    if (selected.load() == wildcardProbe) {
        Serial.printf("WILDCARD,channel=1,heard=%u\n", captured.load());
    } else if (selected.load() == fleetControl) {
        Serial.printf("FLEET,ready=%u,channel=6,beacons=%u\n", unsigned(ready), captured.load());
    } else Serial.printf("WITNESS,ready=%u,channel=%u,heard=%u\n", unsigned(ready), selected.load(), captured.load());
    delay(250);
}

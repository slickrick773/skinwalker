// The rule bench's Wi-Fi channel and its USB START line, apart from the radio so the desk
// tests can run them. Pads always send on channel 1; only the USB bench picks another.
#pragma once
#include <cstdlib>
#include <cstring>

// Channels a Wi-Fi fixture may be sent on. The handheld sets the radio's country to US (the
// owner's choice, 2026-12-13; wifi_fixture.h, before any Wi-Fi start). The pinned driver's US
// table (esp_wifi_regulatory.c in its libesp_wifi.a) gives 2.4 GHz 1 to 11 and 5 GHz 36 to 48,
// 52 to 64 and 100 to 144 (radar channels, which a soft AP may not use), 149 to 165 and 173
// to 177. Here: 1 to 11, 36 to 48 and 149 to 165. Not 12 or 13, not radar channels, not 173
// to 177. Under the driver's default country ("01") 149 failed on a board (START,39,0,radio):
// its 5 GHz list is 36 to 64 only. The fixture checks the driver's own country again before
// it starts.
inline bool fixtureChannelAllowed(unsigned channel) {
    if (channel >= 1 && channel <= 11) return true;
    switch (channel) {
    case 36: case 40: case 44: case 48:
    case 149: case 153: case 157: case 161: case 165: return true;
    default: return false;
    }
}
inline bool fiveGhzChannel(unsigned channel) { return channel > 14; }

// START,<profile id>,<timing>[,<channel>]. Without a channel it means channel 1, as before.
struct BenchStart {
    unsigned long id = 0;
    unsigned mode = 0;        // Index into the timing names; equal to `count` when unknown.
    unsigned channel = 1;
    bool namedChannel = false;
};
// Null when the line reads, else the reason ("format"). The timing and channel are checked
// by the caller, which knows what they may be.
inline const char* parseBenchStart(const char* line, const char* const* timings, unsigned count, BenchStart& out) {
    out = BenchStart{};
    if (strncmp(line, "START,", 6)) return "format";
    char* end = nullptr;
    out.id = strtoul(line + 6, &end, 10);
    if (end == line + 6 || *end != ',' || out.id > 0xFFFF) return "format";
    const char* timing = end + 1;
    const char* comma = strchr(timing, ',');
    const size_t length = comma ? size_t(comma - timing) : strlen(timing);
    out.mode = 0;
    while (out.mode < count && (strlen(timings[out.mode]) != length || strncmp(timing, timings[out.mode], length)))
        ++out.mode;
    if (comma) {
        const char* digits = comma + 1;
        if (*digits < '0' || *digits > '9') return "format";
        const unsigned long channel = strtoul(digits, &end, 10);
        if (*end || channel > 255) return "format";
        out.channel = static_cast<unsigned>(channel);
        out.namedChannel = true;
    }
    return nullptr;
}

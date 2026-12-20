// The witness, run on the desk against what the handheld sends. Reads "case profile" lines
// from bench/rules/cases.csv on stdin: every case's own frame must be taken as that case and
// meet its rule; a near miss from the same address must not.
#include "witness_match.h"
#include "profiles.h"
#include <cassert>
#include <cstdio>
#include <string>
#include <vector>

static std::vector<uint8_t> beaconFrame(const uint8_t* bssid, const char* ssid) {
    std::vector<uint8_t> f(36, 0);
    f[0] = 0x80;
    for (int i = 0; i < 6; ++i) { f[4 + i] = 0xFF; f[10 + i] = f[16 + i] = bssid[i]; }
    f.push_back(0); f.push_back(uint8_t(strlen(ssid)));
    for (const char* c = ssid; *c; ++c) f.push_back(uint8_t(*c));
    f.insert(f.end(), {1, 1, 0x82, 0, 0, 0, 0});   // Rates, then the check sequence.
    return f;
}

int main() {
    unsigned number, id, wifi = 0, ble = 0;
    while (std::scanf("%u %u", &number, &id) == 2) {
        const Profile& p = profiles[id - 1];
        assert(p.id == id);
        bool ok = false;
        if (p.wifiAddress) {
            auto frame = beaconFrame(p.wifiAddress, p.name);
            assert(witness::beacon(frame.data(), frame.size(), ok) == int(number) && ok);
            std::string other = std::string(p.name) + "X";
            frame = beaconFrame(p.wifiAddress, other.c_str());
            assert(witness::beacon(frame.data(), frame.size(), ok) == int(number) && !ok);
            ++wifi;
        } else {
            const auto data = advertisement(p);
            const auto native = fixtureAddress(p);
            uint8_t address[6];
            for (int i = 0; i < 6; ++i) address[i] = native[5 - i];
            assert(witness::advertisement(address, reinterpret_cast<const uint8_t*>(data.bytes), data.size, ok) == int(number) && ok);
            // The same address sending nothing but a name that is not the case's.
            const uint8_t empty[] = {2, 0x01, 0x06, 2, 0x09, '#'};
            assert(witness::advertisement(address, empty, sizeof empty, ok) == int(number) && !ok);
            ++ble;
        }
    }
    assert(wifi + ble == caseCount);
    // The channel the witness is asked to listen on, over USB.
    for (unsigned c : {1u, 6u, 11u, 13u, 36u, 48u, 52u, 144u, 149u, 165u, 177u}) assert(witness::listenChannel(c));
    for (unsigned c : {0u, 14u, 35u, 37u, 145u, 148u, 150u, 178u, 255u}) assert(!witness::listenChannel(c));
    {
        witness::Input in;
        unsigned channel = 99;
        auto feed = [&](const char* text) { char last = 0; for (const char* p = text; *p; ++p) { const char r = in.feed(*p, channel); if (r) last = r; } return last; };
        assert(feed("?") == '?');
        assert(feed("C36\n") == 'C' && channel == 36);
        assert(feed("C6\r") == 'C' && channel == 6);
        assert(feed("C6x\n") == 'C' && channel == 0);
        assert(feed("C1490\n") == 'C' && channel == 0);
        assert(feed("C\n") == 'C' && channel == 0);
        assert(feed("C1?\n") == 'C' && channel == 0);   // A question inside a line spoils it.
        assert(feed("x?") == '?');
    }
    std::printf("Witness: %u Wi-Fi and %u BLE cases taken from the handheld's own frames; near misses refused\n", wifi, ble);
}

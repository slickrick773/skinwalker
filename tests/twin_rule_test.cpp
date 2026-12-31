// The EVIL TWIN pad beside Lookout's own rule for it, by Lookout's own code: told once on TIMED and on 12 MIN, not on SINGLE.
#include <cstdio>
#include "skateboard/core/beacon_frame.h"
#include "twin_watch.h"
#include "profiles.h"
#include "schedule.h"
#include <cassert>
#include <cstring>

// How often a Lookout tells the pad, sweeping past channel 1 every `every` ms from `first` on while `timing` plays.
static unsigned told(Timing timing, uint32_t first, uint32_t every, const uint8_t* lockedAs = nullptr) {
    static lookout::airalert::TwinWatch::Room room;
    room = {};
    lookout::airalert::TwinWatch watch;
    watch.room(&room);
    const auto frames = air_raw(profiles[319]);
    skateboard::core::BeaconNetwork heard[2]{};
    for (int i = 0; i < 2; ++i) assert(skateboard::core::beaconNetwork(frames.bytes[i], frames.size[i], 1, -40, heard[i]));
    if (lockedAs) std::memcpy(heard[1].bssid, lockedAs, 6);
    const lookout::airalert::Net nets[2]{{heard[0].name, heard[0].bssid, heard[0].security == 0}, {heard[1].name, heard[1].bssid, heard[1].security == 0}};
    assert(nets[0].open && !nets[1].open);
    const int8_t signals[2]{-40, -40}; const uint8_t channels[2]{1, 1};
    unsigned count = 0;
    for (uint32_t ms = first; ms < 900000; ms += every) {
        const uint32_t part = ms / scenario(timing).phaseMs;                      // On, off, on, off.
        const bool on = part < scenario(timing).periods && part % 2 == 0;
        lookout::airalert::TwinWatch::Found found{};
        if (!watch.pass(nets, on ? 2 : 0, signals, channels, ms + 1000, nullptr, found).told) continue;
        assert(!std::strcmp(found.name, twinName) && !std::memcmp(found.address, twinOpenBssid, 6));
        ++count;
    }
    return count;
}

int main() {
    constexpr uint8_t oneMaker[6]{0x02,0x77,0x11,0x00,0x0C,0x02};                 // What v0.2.0 sent.
    for (const uint32_t every : {5000u, 6500u, 8000u}) for (uint32_t first = 0; first < every; first += 500) {
        assert(told(Timing::Timed, first, every) == 1);
        assert(told(Timing::Presence, first, every) == 1);
        assert(told(Timing::Single, first, every) == 0);
        assert(told(Timing::Timed, first, every, oneMaker) == 0 && told(Timing::Presence, first, every, oneMaker) == 0);
    }
    std::puts("evil twin pad: told once on TIMED and 12 MIN by Lookout's own rule");
}

// Inject made-up sightings into the pinned receiver at the scan-result boundary.
#include "network_tracker.h"
#include "name_watchlist.h"
#include "watchlist_data.h"
#include <cassert>
#include <cstdio>
#include <cstring>
#include <iterator>

int main() {
    using namespace lookout;
    recon::Watchlist rules{watchdata::entries, std::size(watchdata::entries),
                           nullptr, 0, nameWatchShippedEntries, nameWatchShipped};
    // Both controls advertise the vendor name on a locally administered address.
    // The two positives carry neutral names to exercise the address path alone.
    const NetworkTracker::Sighting cases[] = {
        {{0x02,0x30,0x44,0,0,1}, "Cradlepoint SYNTH", 6,20,1,-55},
        {{0x02,0xE0,0x1C,0,0,2}, "Cradlepoint SYNTH", 6,20,1,-55},
        {{0x00,0x30,0x44,0,0,1}, "FLEET SYNTH", 6,20,1,-55},
        {{0x00,0xE0,0x1C,0,0,2}, "FLEET SYNTH", 6,20,1,-55},
    };
    for (unsigned i = 0; i < std::size(cases); ++i) {
        NetworkTracker tracker;
        tracker.watch(&rules);
        assert(tracker.pass(&cases[i], 1, 1000));
        const auto snapshot = tracker.store().acquire();
        assert(snapshot->count == 1);
        const auto match = snapshot->rows[0].watch;
        if (i < 2) {
            assert(!match && tracker.alerted() == 0);
        } else {
            // Routers mark the row only since Lookout 9b99930: matched and labelled, not alerted.
            assert(match && tracker.alerted() == 0);
            assert(!std::strcmp(rules.label(match), "CRADLEPOINT"));
            assert(rules.tier(match) == recon::watchCorroborate);
        }
    }
    std::puts("Fleet Wi-Fi scan records: two Cradlepoint rows marked without an alert, two controls received without a match.");
}

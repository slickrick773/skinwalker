// Exercise each reviewed inventory row at the Wi-Fi scan-result boundary.
#include "network_tracker.h"
#include "watchlist_data.h"
#include <cassert>
#include <iostream>
#include <iterator>
#include <set>
#include <sstream>
#include <string>

int main() {
    using namespace lookout;
    const auto& entries = watchdata::entries;
    recon::Watchlist rules{entries, std::size(entries)};
    std::set<unsigned> exercised;
    unsigned alerts = 0;
    std::string line;
    while (std::getline(std::cin, line)) {
        std::istringstream record(line);
        std::string label, prefix, tier;
        assert(std::getline(record, label, '\t') && std::getline(record, prefix, '\t') &&
               std::getline(record, tier));
        assert(tier == "Alert" || tier == "Corroborate");
        unsigned bits = static_cast<unsigned>(prefix.size() * 4);
        unsigned long long value = std::stoull(prefix, nullptr, 16) << (48 - bits);
        value |= 0xA01;  // Invented suffix fits even the smallest supported block.
        NetworkTracker::Sighting observation{{}, "SYNTH FLEET", 6, 20, 1, -50};
        for (unsigned i = 0; i < 6; ++i)
            observation.bssid[i] = static_cast<uint8_t>(value >> (40 - 8 * i));
        NetworkTracker tracker;
        tracker.watch(&rules);
        assert(tracker.pass(&observation, 1, 1000));
        auto rows = tracker.store().acquire();
        assert(rows->count == 1);
        auto match = rows->rows[0].watch;
        bool alert = tier == "Alert";
        assert(match && label == rules.label(match) && entries[match-1].bits == bits);
        assert(rules.tier(match) == (alert ? recon::watchAlert : recon::watchCorroborate));
        assert(bool(rows->rows[0].hit) == alert && exercised.insert(match).second);
        alerts += alert;
        observation.bssid[0] |= 2;
        NetworkTracker control;
        control.watch(&rules);
        assert(control.pass(&observation, 1, 1000));
        auto controls = control.store().acquire();
        assert(controls->count == 1 && !controls->rows[0].watch && !controls->rows[0].hit);
    }
    assert(exercised.size() == rules.count);
    std::cout << exercised.size() << " vendor prefixes, " << alerts << " alerts, "
              << exercised.size()-alerts << " corroborating, all local controls unmatched\n";
}

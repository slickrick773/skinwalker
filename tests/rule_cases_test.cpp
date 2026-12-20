// The rule bench's expectations (bench/rules/cases.csv) against Lookout's own match code at
// the pin: what the case's profile sends must get exactly the label and tier its rule row
// says. Reads "profile<TAB>label<TAB>tier" lines on stdin, tier 0 alert, 1 corroborate, 2 warn.
#include "ble_watchlist.h"
#include "watchlist_data.h"
#include "name_watchlist.h"
#include "../src/profiles.h"
#include <cassert>
#include <cstdio>
#include <cstring>
#include <iostream>
#include <string>

int main() {
    using namespace lookout;
    recon::Watchlist rules{};
    rules.entries = watchdata::entries;
    rules.count = sizeof(watchdata::entries) / sizeof(watchdata::entries[0]);
    rules.ble = bleWatchShippedEntries;
    rules.bleCount = bleWatchShipped;
    rules.names = nameWatchShippedEntries;
    rules.nameCount = nameWatchShipped;
    std::string line;
    unsigned checked = 0;
    while (std::getline(std::cin, line)) {
        const auto a = line.find('\t'), b = line.rfind('\t');
        const unsigned id = std::stoul(line.substr(0, a));
        const std::string label = line.substr(a + 1, b - a - 1);
        const int tier = std::stoi(line.substr(b + 1));
        const Profile& p = profiles[id - 1];
        assert(p.id == id);
        uint16_t hit = 0;
        if (p.wifiAddress) hit = (p.wifiAddress[0] & 0x02) ? rules.matchName(p.name) : rules.match(p.wifiAddress);
        else hit = rules.matchBle(p.company ? p.company : recon::noCompany, p.name, p.service, p.makerData ? p.makerData : 0xFFFF);
        if (!hit || label != rules.label(hit) || rules.tier(hit) != tier) {
            std::fprintf(stderr, "profile %u: want %s tier %d, Lookout gives %s tier %d\n", id, label.c_str(), tier,
                         rules.label(hit), hit ? int(rules.tier(hit)) : -1);
            return 1;
        }
        ++checked;
    }
    std::printf("%u rule-bench cases get their rule's label and tier from Lookout's matcher\n", checked);
}

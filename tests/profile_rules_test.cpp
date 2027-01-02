// Compile with the Lookout source and Skinwalker's pinned Skateboard includes.
#include "ble_watchlist.h"
#include "watchlist_data.h"
#include "name_watchlist.h"
#include "flock_probe.h"
#include "skateboard/core/remote_id.h"
#include "skateboard/core/beacon_frame.h"
#include "../src/profiles.h"
#include <cassert>
#include <cstring>
#include <set>

static std::size_t vendorOf(const Profile& p) {
    for (std::size_t i = 0; i < sizeof vendorCases / sizeof vendorCases[0]; ++i) if (p.wifiAddress == vendorCases[i].address) return i;
    assert(!"no such vendor case");
    return 0;
}

int main() {
    using namespace lookout;
    recon::Watchlist rules{};
    rules.ble = bleWatchShippedEntries;
    rules.bleCount = bleWatchShipped;
    rules.names = nameWatchShippedEntries;
    rules.nameCount = nameWatchShipped;
    const struct { const char* label; int tier; } expected[] = {
        {"FLIPPER", recon::watchAlert},
        {"MESHTASTIC", recon::watchCorroborate},
        {"WARDRIVE RIG", recon::watchCorroborate},
        {"FLIPPER", recon::watchAlert},
        {"FLIPPER", recon::watchAlert},
        {"BODY CAM", recon::watchWarn},
        {"TRACKER", recon::watchCorroborate},
        {"TRACKER", recon::watchCorroborate},
        {"TRACKER", recon::watchCorroborate},
        {"TRACKER", recon::watchCorroborate},
        {"DRONE ID", recon::watchAlert},
        {"CAM GLASSES", recon::watchCorroborate},
        {"SMART GLASSES", recon::watchCorroborate},
        {"SMART GLASSES", recon::watchWarn},
        {"SMART GLASSES", recon::watchWarn},
        {"SMART GLASSES", recon::watchWarn},
        {"GUNSHOT SENSOR", recon::watchCorroborate},      // Marked only again since 2026-12-18.
        {"GUNSHOT SENSOR", recon::watchCorroborate},
        {"GUNSHOT SENSOR", recon::watchCorroborate},
        {"GUNSHOT SENSOR", recon::watchCorroborate},
        {"GUNSHOT SENSOR", recon::watchCorroborate},
    };
    static_assert(sizeof expected / sizeof expected[0] == 21);
    // From 281: what Lookout's rules at ce063c2 added, in the order of the profiles.
    const struct { const char* label; int tier; } added[] = {
        // Since 2026-12-18: the Penguin name and the maker's number are medium alerts, the pack's own name high,
        // the dated serial marks the row.
        {"FLOCK BATTERY", recon::watchWarn}, {"FLOCK BATTERY", recon::watchAlert}, {"FLOCK BATTERY", recon::watchWarn},
        {"FLOCK BATTERY", recon::watchCorroborate},
        {"AIRTAG", recon::watchCorroborate}, {"FIND MY TAG", recon::watchCorroborate}, {"AIRPODS", recon::watchCorroborate},
        {"APPLE DEVICE", recon::watchCorroborate},
        {"FLIPPER", recon::watchAlert}, {"FLIPPER", recon::watchAlert},
        {"CAM GLASSES", recon::watchAlert}, {"CAM GLASSES", recon::watchWarn}, {"CAM GLASSES", recon::watchWarn},
        {"SMART GLASSES", recon::watchCorroborate},
        {"ACTION CAM", recon::watchAlert}, {"ACTION CAM", recon::watchAlert}, {"ACTION CAM", recon::watchAlert}, {"ACTION CAM", recon::watchAlert},
        {"RADIO", recon::watchWarn}, {"RADIO", recon::watchWarn}, {"RADIO", recon::watchWarn},
        {"DJI GEAR", recon::watchWarn},
        {"CAMERA", recon::watchCorroborate}, {"CAMERA", recon::watchCorroborate}, {"CAMERA", recon::watchCorroborate}, {"CAMERA", recon::watchCorroborate},
        {"RECORDER", recon::watchWarn}, {"FLOCK NAME", recon::watchWarn},
    };
    static_assert(sizeof added / sizeof added[0] == 308 - 280);
    skateboard::core::RemoteId drone;
    std::set<unsigned> matchedVendors;
    for (const auto& p : profiles) {
        if (p.rawKind != RawKind::None) continue;   // Read from the frame, not the fields: checked by air_raw() below.
        if (p.asks) {           // Lookout's own reading of the request, and what it makes of the answer.
            const auto request = asking(p);
            const char* reads = flockProbe(request.bytes, request.size);
            assert(reads && !std::strcmp(reads, p.asks == 1 ? flockAsks : flockMaybe));
            const auto hit = rules.matchName(reads);
            assert(hit && !std::strcmp(rules.names[hit - rules.bleCount - 1].label, "FLOCK WI-FI"));
            assert(rules.tier(hit) == (p.asks == 1 ? recon::watchWarn : recon::watchCorroborate));
            continue;
        }
        if (p.raw) {            // A Bluetooth Remote ID message: the service's data from byte 4.
            const auto sent = advertisement(p);
            assert(sent.size == 31 && sent.bytes[0] == 30 && p.service == 0xFFFA);
            assert(drone.read(reinterpret_cast<const uint8_t*>(sent.bytes) + 6, 25));
            const auto hit = rules.matchBle(recon::noCompany, "", p.service, 0xFFFF);
            assert(hit && rules.tier(hit) == recon::watchAlert && !std::strcmp(rules.label(hit), "DRONE ID"));
            continue;
        }
        if (p.wifiAddress) {
            const recon::Watchlist vendors{watchdata::entries, sizeof(watchdata::entries)/sizeof(watchdata::entries[0])};
            const auto hit=vendors.match(p.wifiAddress);
            if (p.wifiAddress[0] & 0x02) {  // Name fixture: only the network name may match.
                assert(!hit);
                const auto named = rules.matchName(p.name);
                const bool spy = p.id >= 333 && p.id <= 335, fleet = p.id == 324;   // Hidden cameras are a medium alert; a fleet's camera marks the row.
                assert(named && rules.tier(named) == (spy ? recon::watchWarn : fleet ? recon::watchCorroborate : recon::watchAlert));
                const char* label = rules.names[named - rules.bleCount - 1].label;
                assert(!std::strcmp(label, spy ? "SPY CAMERA" : std::strcmp(p.label, "NAME GOPRO") ? "DASH CAM" : "ACTION CAM"));
                continue;
            }
            if (p.id == 126) { assert(!hit); continue; }  // A414F2: Lookout no longer lists it.
            const char* expectedVendor = (p.id == 40 || p.id == 41) ? "UTILITY INC" : p.id >= 44 ? vendorCases[vendorOf(p)].vendor : p.label;
            assert(hit && matchedVendors.insert(hit).second && !std::strcmp(vendors.label(hit),expectedVendor) && vendors.tier(hit)==(p.id < 44 ? (p.id == 42 ? recon::watchCorroborate : recon::watchAlert)   // 42 is AirLink: routers mark the row only since Lookout 9b99930.
                   : vendorCases[vendorOf(p)].alert ? recon::watchAlert : recon::watchCorroborate));
            continue;
        }
        if (p.id < 9) continue;
        const auto hit = rules.matchBle(p.company ? p.company : recon::noCompany, p.name, p.service, p.makerData ? p.makerData : 0xFFFF);
        if (p.id >= 325) {       // What Lookout listed between 0.9 and 0.11, in the order of the profiles.
            const struct { const char* label; int tier; } later[] = {
                {"MESHCORE", recon::watchCorroborate}, {"KARR ALARM", recon::watchCorroborate}, {"KARR ALARM", recon::watchCorroborate},
                {"SMARTTAG", recon::watchCorroborate}, {"CAM GLASSES", recon::watchWarn},
                {"MOTIVE", recon::watchAlert}, {"MOTIVE", recon::watchAlert}, {"MOTIVE", recon::watchAlert},
            };
            assert(p.id - 325 < sizeof later / sizeof later[0]);
            const auto& want = later[p.id - 325];
            assert(hit && !std::strcmp(rules.label(hit), want.label) && rules.tier(hit) == want.tier);
            assert(advertisement(p).size);
        } else if (p.id >= 281) {
            const auto& want = added[p.id - 281];
            assert(hit && !std::strcmp(rules.label(hit), want.label) && rules.tier(hit) == want.tier);
            // The bytes sent read back as the kit reads them.
            const auto sent = advertisement(p);
            assert(sent.size);
            if (p.company == 0x004C) {
                const auto* made = reinterpret_cast<const uint8_t*>(sent.bytes) + 3 + 2 + std::strlen(p.name);
                assert(made[0] == 6 && made[1] == 0xFF && recon::bleMakerData(0x004C, made + 4, 3) == p.makerData);
            }
        } else if (p.id >= 279) {      // Find Hub tags mark the row, and alert only if they stay.
            assert(hit && rules.tier(hit) == recon::watchCorroborate);
            assert(!std::strcmp(rules.ble[hit - 1].label, "FIND HUB TAG"));
            // The service alone, or another first byte, is on no line.
            assert(!rules.matchBle(recon::noCompany, p.name, p.service, 0xFFFF));
            assert(!rules.matchBle(recon::noCompany, p.name, p.service, recon::bleDataBegins(0x00)));
        } else if (p.id >= 277) {      // BLE serial modules mark the row only.
            assert(hit && rules.tier(hit) == recon::watchCorroborate);
            assert(!std::strcmp(rules.ble[hit - 1].label, "BLE SERIAL"));
        } else if (p.id == 276) {      // Launch: an ordinary word, off Lookout's list since 2026-12-18. A control now.
            assert(!hit);
        } else if (p.id >= 258) {
            assert(hit && rules.tier(hit) == (p.company == 0x1A2B ? recon::watchCorroborate : recon::watchAlert));   // 0x1A2B is registered to no one: marks the row.
            assert(!std::strcmp(rules.ble[hit - 1].label, p.id < 263 ? "ACTION CAM" : "ADULT TOY"));
        } else if (p.id >= 18) {
            const auto& want = expected[p.id - 18];
            assert(hit && !std::strcmp(rules.ble[hit - 1].label, want.label));
            assert(rules.tier(hit) == want.tier);
        } else if (p.id == 14 || p.id == 15 || p.id == 17) {
            assert(!hit);
        } else if (p.id == 16) {
            assert(hit && !std::strcmp(rules.ble[hit - 1].label, "FLOCK NAME"));
            assert(rules.tier(hit) == recon::watchAlert);
        } else {
            assert(hit && !std::strcmp(rules.ble[hit - 1].label, "AXON GEAR"));
            assert(rules.tier(hit) == recon::watchAlert);
        }
    }
    {   // The three from-the-air pads send exactly the frames Lookout's air_alerts.h reads. Made-up addresses,
        // but the Pwnagotchi signer is the real one, since that is the whole signature.
        const auto pwn = air_raw(profiles[318]);   // id 319
        assert(profiles[318].rawKind == RawKind::Pwnagotchi && pwn.count == 1);
        assert((pwn.bytes[0][0] & 0xFC) == 0x80 && !std::memcmp(pwn.bytes[0] + 10, pwnagotchiSigner, 6));
        assert(pwn.bytes[0][24 + 12] == 0 && pwn.bytes[0][24 + 13] == 0);  // No name in the beacon.
        const auto tw = air_raw(profiles[319]);    // id 320
        assert(profiles[319].rawKind == RawKind::EvilTwin && tw.count == 2);
        skateboard::core::BeaconNetwork open{}, lock{};
        assert(skateboard::core::beaconNetwork(tw.bytes[0], tw.size[0], 1, -40, open) && open.security == 0);
        assert(skateboard::core::beaconNetwork(tw.bytes[1], tw.size[1], 1, -40, lock) && lock.security == 1);
        assert(!std::strcmp(open.name, twinName) && !std::strcmp(lock.name, twinName) && std::memcmp(open.bssid, lock.bssid, 6));
        assert((open.bssid[0] & 2) && (lock.bssid[0] & 2) && !(open.bssid[0] & 1) && !(lock.bssid[0] & 1));   // Made up, both, and one sender's.
    }
    // The made-up drone, put together from its four messages.
    assert(!std::strcmp(drone.id, "SKINWALKERTEST000001") && !std::strcmp(drone.pilotId, "NO SUCH PILOT"));
    assert(drone.idKind == 1 && drone.status == 2 && drone.height == 50 && drone.speed == 50 && drone.heading == 90);
    assert(drone.latitude == 10000 && drone.longitude == 10000 && drone.pilotPlace == 1);
    assert(drone.pilotLatitude == 20000 && drone.pilotLongitude == 10000);
    auto flock = rules.matchName("Flock-SYNTH");
    assert(flock && rules.tier(flock) == recon::watchAlert);
    assert(!rules.matchName("FlocX-SYNTH"));
    for (const char* name : {"AB2-SYNTH","AB3-SYNTH","AB4-SYNTH"}) {
        const auto hit = rules.matchName(name);
        assert(hit && rules.tier(hit) == recon::watchAlert);
        assert(!std::strcmp(rules.names[hit - rules.bleCount - 1].label, "BODY CAM"));
    }
    for (const char* name : {"AB2XSYNTH","AB3XSYNTH","AB4XSYNTH"})
        assert(!rules.matchName(name));
    auto axon = rules.matchName("AXON-SYNTH");
    assert(axon && rules.tier(axon) == recon::watchAlert);
    assert(!rules.matchName("AXONXSYNTH"));
    assert(matchedVendors.size() == sizeof(watchdata::entries) / sizeof(watchdata::entries[0]));
    auto pineapple = rules.matchName("Pineapple_SYNTH");
    assert(pineapple && rules.tier(pineapple) == recon::watchAlert);
    assert(!rules.matchName("PineapplX_SYNTH"));
}

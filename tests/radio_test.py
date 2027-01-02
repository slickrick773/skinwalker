from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
source = (root / "src/radio_run.h").read_text()
body = source[source.index("struct FixtureRadio"):]
prefix = r'''
#include "profiles.h"
static struct { bool stuck=false;bool fault() const{return stuck;} bool enabled() const {return false;} } nodeController;
#include "schedule.h"
#include <cassert>
#include <string>
#include <utility>
#include <vector>

struct Log {
    template<class... T> void printf(const char*, T...) {}
    void println(const char*) {}
};
static Log Serial;

constexpr int BLE_HS_EALREADY = 2;
struct Adv {
    bool expireAtStop = false;
    bool on = false, startOk = true, stopOk = true, dataOk = true;
    int stops = 0, loads = 0, timeout = 0;
    std::string payload;
};
static Adv adv;
static constexpr int BLE_OWN_ADDR_RANDOM = 1, BLE_GAP_CONN_MODE_NON = 3, BLE_GAP_DISC_MODE_NON = 4;
struct ble_gap_adv_params {int conn_mode,disc_mode,itvl_min,itvl_max;};
static bool addressOk=true;
static std::array<uint8_t,6> loadedAddress{};
static int ble_hs_id_set_rnd(uint8_t* value){
    assert(!adv.on);
    std::memcpy(loadedAddress.data(),value,loadedAddress.size());
    return !addressOk;
}
static int ble_gap_adv_set_data(const uint8_t* data,int n){
    assert(!adv.on);++adv.loads;
    if(adv.dataOk)adv.payload.assign(reinterpret_cast<const char*>(data),n);
    return !adv.dataOk;
}
static bool ble_gap_adv_active(){return adv.on;}
static int ble_gap_adv_start(int type,void*,int ms,ble_gap_adv_params* p,void*,void*){
    assert(!adv.on && ms>0 && ms%1000==0 && type==BLE_OWN_ADDR_RANDOM);
    assert(p->conn_mode==BLE_GAP_CONN_MODE_NON && p->disc_mode==BLE_GAP_DISC_MODE_NON);
    assert(p->itvl_min==160 && p->itvl_max==160);
    adv.timeout=ms/1000;
    return !(adv.on=adv.startOk);
}
static int ble_gap_adv_stop(){
    ++adv.stops;
    if(adv.expireAtStop){assert(adv.on);adv.on=false;return BLE_HS_EALREADY;}
    if(adv.stopOk)adv.on=false;
    return !adv.stopOk;
}
struct WifiStub {
    bool running=false, failStop=false;
    bool failStart=false;
    unsigned deadline=0, profileId=0, channel=0;
    bool on(){return running;}
    bool error(){return false;}
    bool start(const Profile& p,unsigned seconds,unsigned c){
        assert(p.wifiAddress);profileId=p.id;deadline=seconds;channel=c;
        if(failStart)return false;
        running=true;return true;}
    const char* failedCall(){return failStart?"esp_wifi_set_config":nullptr;}
    int failedErr(){return failStart?0x102:0;}
    bool stop(){running=failStop;return !running;}
};
static WifiStub wifiFixture;
static uint8_t fixtureChannel = 1;
static bool startRefused = false;
static Schedule schedule;
static std::size_t selected = 0;
static bool radioReady = true, active = false, fault = false;
static bool reportedActive = false, reportedFault = false;
static unsigned reported = UINT32_MAX, transmitPhase = Schedule::idlePhase;
static void reset() {
    schedule = {};
    adv = {};
    selected = 0;
    active = fault = false;
    radioReady = addressOk = true;
    transmitPhase = Schedule::idlePhase;
}
'''
suffix = r'''
static void checkProfile(std::size_t index, unsigned id, const char* name,
                         std::initializer_list<uint8_t> evidence) {
    reset();
    selected = index;
    radioTick(0);
    assert(!adv.on && adv.loads == 0);

    schedule.start(10);
    radioTick(10);
    assert(active && adv.on && !fault && adv.loads == 1 && adv.timeout == 15);
    assert(profiles[index].id == id);
    const std::array<uint8_t, 6> expected{static_cast<uint8_t>(id + 1), static_cast<uint8_t>(0x20 | ((id + 1) >> 8)), 0, 0, 0, 0xC2};
    assert(loadedAddress == expected);

    std::vector<uint8_t> bytes(adv.payload.begin(), adv.payload.end());
    assert(bytes.size() <= 31);
    assert(bytes[0] == 2 && bytes[1] == 0x01 && bytes[2] == 0x06);
    assert(bytes[3] == std::strlen(name) + 1 && bytes[4] == 0x09);
    assert(adv.payload.substr(5, std::strlen(name)) == name);
    assert(std::vector<uint8_t>(bytes.begin() + 4 + bytes[3], bytes.end()) ==
           std::vector<uint8_t>(evidence));
}
int main() {
    reset();adv.on=true;adv.stopOk=false;nodeController.stuck=true;
    radioTick(0);assert(!fault && !active && adv.on && !adv.stops);
    adv.on=false;adv.stopOk=true;nodeController.stuck=false;
    schedule.start(1);radioTick(1);assert(active && adv.on && !fault);
    static_assert(profileCount == 389);   // + two from-the-air Wi-Fi pads, and what Lookout listed up to and after 0.11.2.
    reset();selected=38;
    schedule.start(1000,Timing::Single);
    radioTick(1000);
    assert(active && wifiFixture.running && wifiFixture.deadline==15 && !adv.on && schedule.startedWindows==1);
    assert(wifiFixture.channel==1);
    radioTick(16000);assert(!active && !wifiFixture.running && schedule.running);
    radioTick(31000);assert(!schedule.running);
    schedule.start(32000,Timing::Single);radioTick(32000);
    schedule.stop();wifiFixture.failStop=true;radioTick(32500);assert(fault && active);
    wifiFixture.failStop=false;radioTick(32501);assert(!active);
    reset();
    // The run's channel reaches the fixture.
    selected=38;fixtureChannel=149;schedule.start(1000,Timing::Single);radioTick(1000);
    assert(active && wifiFixture.channel==149);schedule.stop();radioTick(1001);assert(!active);
    fixtureChannel=1;
    reset();
    // A start the fixture refuses, radio off: a fault the bench may clear.
    selected=38;wifiFixture.failStart=true;schedule.start(1000,Timing::Single);radioTick(1000);
    assert(fault && startRefused && !active && !schedule.running);
    wifiFixture.failStart=false;startRefused=false;
    reset();
    checkProfile(0, 1, "FLIPPER",  {3, 0x03, 0x82, 0x30});
    checkProfile(1, 2, "FIND MY",  {5, 0xFF, 0x4C, 0, 0x12, 0x19});
    checkProfile(2, 3, "TILE A",   {3, 0x03, 0xED, 0xFE});
    checkProfile(3, 4, "TILE B",   {3, 0x03, 0xEC, 0xFE});
    checkProfile(4, 5, "TILE C",   {3, 0x03, 0x84, 0xFD});
    checkProfile(5, 6, "SMARTTAG", {3, 0x03, 0x5A, 0xFD});
    checkProfile(6, 7, "BATTERY",  {3, 0x03, 0x0F, 0x18});
    checkProfile(7, 8, "MAKER",    {3, 0xFF, 0x4C, 0});

    checkProfile(8, 9, "AXON A", {3, 3, 0x81, 0xFC});
    checkProfile(9, 10, "AXON B", {3, 3, 0x6B, 0xFE});
    checkProfile(10, 11, "AXON C", {3, 3, 0x6C, 0xFE});
    checkProfile(11, 12, "AXON M", {3, 0xFF, 0x4D, 0x03});
    checkProfile(12, 13, "Axon Device", {});
    checkProfile(257, 258, "GOPRO 02F2", {3, 0xFF, 0xF2, 0x02});
    checkProfile(258, 259, "GOPRO FEA6", {3, 0x03, 0xA6, 0xFE});
    checkProfile(264, 265, "TOY 026C", {5, 0xFF, 0x6C, 0x02, 0xFF, 0x21});
    checkProfile(265, 266, "SF ", {3, 0xFF, 0x5D, 0x00});
    checkProfile(270, 271, "The Handy", {});
    checkProfile(278, 279, "HUB 40", {4, 0x16, 0xAA, 0xFE, 0x40});
    checkProfile(279, 280, "HUB 41", {4, 0x16, 0xAA, 0xFE, 0x41});
    checkProfile(280, 281, "Penguin-1234567890", {});
    checkProfile(282, 283, "PACK 09C8", {3, 0xFF, 0xC8, 0x09});
    checkProfile(284, 285, "TAG", {6, 0xFF, 0x4C, 0, 0x12, 0x19, 0x10});
    checkProfile(287, 288, "PHONE", {6, 0xFF, 0x4C, 0, 0x12, 0x19, 0x00});
    checkProfile(290, 291, "GLASSES AB", {3, 0xFF, 0x53, 0x0D, 3, 0x03, 0x5F, 0xFD});
    // The drone's four messages: whole packets, one address.
    for (std::size_t index = 314; index < 318; ++index) {
        reset(); selected = index; schedule.start(10); radioTick(10);
        assert(active && adv.payload.size() == 31 && !std::memcmp(adv.payload.data(), profiles[index].raw, 31));
        assert(loadedAddress == fixtureAddress(profiles[314]));
    }
    checkProfile(13, 14, "Axon DevicX", {});
    checkProfile(14, 15, "SERVICE", {3, 3, 0x80, 0xFC});
    checkProfile(15, 16, "Flock", {});
    checkProfile(16, 17, "FlocX", {});
    checkProfile(17, 18, "Flipper", {});
    checkProfile(18, 19, "Meshtastic", {});
    checkProfile(19, 20, "WardriveESP", {});
    checkProfile(20, 21, "FLIPPER 3081", {3, 3, 129, 48});
    checkProfile(21, 22, "FLIPPER 3083", {3, 3, 131, 48});
    checkProfile(22, 23, "BodyWorn", {});
    checkProfile(23, 24, "TRACKER FCB2", {3, 3, 178, 252});
    checkProfile(24, 25, "TRACKER FE33", {3, 3, 51, 254});
    checkProfile(25, 26, "TRACKER FE65", {3, 3, 101, 254});
    checkProfile(26, 27, "TRACKER 08C3", {3, 255, 195, 8});
    checkProfile(27, 28, "DRONE FFFA", {3, 3, 250, 255});
    checkProfile(28, 29, "GLASSES FD5F", {3, 3, 95, 253});
    checkProfile(29, 30, "GLASSES 0D53", {3, 255, 83, 13});
    checkProfile(30, 31, "GLASSES 03C2", {3, 255, 194, 3});
    checkProfile(31, 32, "GLASSES 060C", {3, 255, 12, 6});
    checkProfile(32, 33, "GLASSES FE45", {3, 3, 69, 254});
    checkProfile(33, 34, "SENSOR 3100", {3, 3, 0, 49});
    checkProfile(34, 35, "SENSOR 3200", {3, 3, 0, 50});
    checkProfile(35, 36, "SENSOR 3300", {3, 3, 0, 51});
    checkProfile(36, 37, "SENSOR 3400", {3, 3, 0, 52});
    checkProfile(37, 38, "SENSOR 3500", {3, 3, 0, 53});

    reset();
    reset(); selected=39; schedule.start(0,Timing::Single);
    radioTick(0);assert(active && wifiFixture.profileId==40 && !adv.on);
    radioTick(7500);assert(active && wifiFixture.profileId==41 && schedule.startedWindows==1);
    radioTick(15000);assert(!active && !wifiFixture.running);
    radioTick(30000);assert(!schedule.running);
    reset(); selected=40;schedule.individual=true;schedule.start(0,Timing::Single);
    radioTick(0);radioTick(7500);assert(wifiFixture.profileId==41);schedule.stop();radioTick(7600);assert(!active);
    for (const auto& family : families) {
        if (profiles[family.ids[0]-1].wifiAddress) {
            reset();
            selected = family.ids[0] - 1;
            schedule.individual = false;
            schedule.start(0, Timing::Single);
            for (unsigned step = 0; step < family.count; ++step) {
                radioTick((step * 15000 + family.count - 1) / family.count);
                assert(active && wifiFixture.profileId == family.ids[step] && !adv.on);
            }
            schedule.stop();
            radioTick(15000);
            assert(!active && !wifiFixture.running);
            // Slow: each variant has a whole 15 s window and then 15 s of quiet, once through.
            reset();
            selected = family.ids[0] - 1;
            schedule.start(0, Timing::Slow, family.count);
            for (unsigned step = 0; step < family.count; ++step) {
                radioTick(step * 30000);
                assert(active && wifiFixture.profileId == family.ids[step] && wifiFixture.deadline == 15);
                radioTick(step * 30000 + 14999);
                assert(active && wifiFixture.profileId == family.ids[step]);
                radioTick(step * 30000 + 15000);
                assert(!active && !wifiFixture.running && schedule.running);
                assert(schedule.startedWindows == step + 1 && schedule.variantsStarted() == step + 1);
            }
            radioTick(family.count * 30000);
            assert(!schedule.running && !active && !fault && schedule.variantsStarted() == family.count);
            // One-tap STOP mid-family leaves the count at what was actually started.
            reset();
            selected = family.ids[0] - 1;
            schedule.start(0, Timing::Slow, family.count);
            radioTick(0);
            schedule.stop();
            radioTick(1);
            assert(!active && !wifiFixture.running && schedule.variantsStarted() == 1);
            continue;
        }
        reset();
        selected = family.ids[0] - 1;
        schedule.start(0, Timing::Single);
        for (unsigned step = 0; step < family.count; ++step) {
            radioTick((step * 15000 + family.count - 1) / family.count);
            assert(active && loadedAddress == fixtureAddress(profiles[family.ids[step] - 1]));
            assert(schedule.variantsStarted() == step + 1);   // BLE timing is unchanged; each start is counted once.
        }
        schedule.stop();
        radioTick(15000);
        assert(!active);
        schedule.individual = true;
        schedule.start(16000, Timing::Single);
        radioTick(16000);
        radioTick(28500);
        assert(active && loadedAddress == fixtureAddress(profiles[selected]));
    }
    reset();
    selected = 33;      // The gunshot sensors, five in order.
    schedule.start(0, Timing::Single);
    for (unsigned step = 0; step < 5; ++step) {
        radioTick(step * 3000);
        assert(active && !fault && adv.loads == int(step + 1));
        assert(loadedAddress == fixtureAddress(profiles[33 + step]));
    }
    radioTick(15000);
    assert(!active && schedule.running);
    radioTick(30000);
    assert(!active && !schedule.running);

    reset();
    schedule.start(0);
    for (unsigned step = 0; step < 6; ++step) {     // FLIPPER's six signals.
        radioTick(step * 2500);
        assert(active && !fault && adv.loads == int(step + 1));
        assert(loadedAddress == fixtureAddress(profiles[transmissionProfile(0, step * 2500)]));
    }
    schedule.stop();
    radioTick(13000);
    assert(!active && !fault);

    reset();
    schedule.start(0);
    radioTick(0);
    assert(active);
    radioTick(15000);
    assert(!active && schedule.running);
    radioTick(30000);
    assert(active && adv.loads == 2);
    radioTick(180000);
    assert(!active && !schedule.running && !fault);

    reset();
    schedule.start(0, Timing::Single);
    radioTick(0);
    adv.on = false; // Normal controller timeout at the quiet boundary.
    radioTick(15000);
    assert(!active && schedule.running && !fault);
    radioTick(30000);
    assert(!active && !schedule.running && !fault);

    // The controller times out after the loop observed advertising but before it stops it.
    reset();schedule.start(0, Timing::Single);radioTick(0);
    assert(active && adv.on);
    adv.expireAtStop=true;radioTick(15000);
    assert(adv.stops==1 && !adv.on && !active && schedule.running && !fault);
    radioTick(30000);assert(!schedule.running && !fault);

    for (bool controllerAlreadyIdle : {false, true}) {
        reset();
        selected = 1; // Continuous Find My presence retains one identity.
        schedule.start(0, Timing::Presence);
        radioTick(0);
        assert(active && adv.timeout == 720);
        radioTick(610000);
        assert(active && schedule.running && adv.loads == 1);
        adv.on = !controllerAlreadyIdle;
        radioTick(720000);
        assert(!active && !adv.on && !schedule.running && !fault);
    }

    reset();
    adv.on = true;
    radioTick(1);
    assert(fault && !active && !adv.on && !schedule.running);

    reset();
    schedule.start(0);
    radioTick(0);
    adv.on = false;
    radioTick(1);
    assert(fault && !schedule.running && !active);

    reset();
    schedule.start(0);
    radioTick(0);
    radioTick(30000); // Controller should not still be sending the first burst.
    assert(fault && !schedule.running && !active);

    for (bool* failing : {&addressOk, &adv.dataOk, &adv.startOk}) {
        reset();
        *failing = false;
        schedule.start(0);
        radioTick(0);
        assert(fault && !active && !schedule.running && !adv.on);
    }

    reset();
    schedule.start(0);
    radioTick(0);
    schedule.stop();
    adv.stopOk = false;
    radioTick(5);
    assert(fault && active && !schedule.running);
    const auto attempts = adv.stops;
    radioTick(6);
    assert(adv.stops > attempts && active);
    adv.stopOk = true;
    radioTick(7);
    assert(!active && !adv.on);
}
'''

with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp)
    (path / "radio.cpp").write_text(prefix + body + suffix)
    subprocess.run([
        "c++", "-std=c++17", "-I" + str(root / "src"), str(path / "radio.cpp"),
        "-o", str(path / "radio-test"),
    ], check=True)
    subprocess.run([str(path / "radio-test")], check=True)
print("Production radio control: fixture bytes, synthetic identities, finite deadlines, and failed-stop retry pass.")

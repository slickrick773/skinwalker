"""The handheld's Wi-Fi fixture against a desk stand-in for the driver (tests/shim_wifi): which
channels it starts on, which call it names when a start fails, and that a failed start with
the radio off leaves no lasting error."""
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
test = r'''
#include "wifi_fixture.h"
#include <cassert>
#include <cstdio>
#include <cstring>

int main() {
    WifiFixture f;
    const Profile& p = profiles[46];
    assert(p.wifiAddress);
    // The driver starts at country "01", which has no 149; the first start sets US, once.
    assert(!shim::allowed(149) && shim::countrySets == 0);
    for (unsigned c : {1u, 6u, 11u, 36u, 40u, 44u, 48u, 149u, 153u, 157u, 161u, 165u}) {
        assert(f.start(p, 15, c) && f.on() && shim::channel == c && !f.failedCall());
        assert(f.stop() && !f.on());
    }
    assert(shim::countrySets == 1 && !strncmp(shim::country.cc, "US", 2));
    // 12, 13, radar channels and 173 to 177 are refused by the fixture before the radio is
    // touched, though the driver would take 173 under US.
    const int configs = shim::configs;
    for (unsigned c : {12u, 13u, 52u, 64u, 100u, 144u, 169u, 173u, 177u}) {
        assert(!f.start(p, 15, c) && !strcmp(f.failedCall(), "fixture") && f.failedErr() == ESP_ERR_INVALID_ARG);
        assert(shim::configs == configs && !f.on() && !f.error());
    }
    assert(shim::allowed(173) && !shim::allowed(52) && !shim::allowed(12));
    // A country that leaves out 36: the fixture's own check names the country, no radio change.
    shim::country.wifi_5g_channel_mask = 0;
    assert(!f.start(p, 15, 36) && !strcmp(f.failedCall(), "country") && f.failedErr() == ESP_ERR_INVALID_ARG);
    assert(shim::configs == configs && !f.on() && !f.error());
    shim::country.wifi_5g_channel_mask = shim::mask5(36, 64) | shim::mask5(149, 165);
    // 2.4 GHz only: no 5 GHz start.
    shim::band = WIFI_BAND_MODE_2G_ONLY;
    assert(!f.start(p, 15, 36) && !strcmp(f.failedCall(), "band_mode") && !f.error());
    shim::band = WIFI_BAND_MODE_AUTO;
    // The driver refusing a call: named with its error; the radio is off, so the next start works.
    shim::failStart = 0x3009;
    assert(!f.start(p, 15, 6) && !strcmp(f.failedCall(), "esp_wifi_start") && f.failedErr() == 0x3009);
    assert(!f.on() && !f.error());
    shim::failStart = ESP_OK;
    assert(f.start(p, 15, 6) && !f.failedCall() && f.stop());
    // Started on another channel than asked: stopped, named, not lasting.
    shim::wrongChannel = true;
    assert(!f.start(p, 15, 6) && !strcmp(f.failedCall(), "channel_check") && !f.on() && !f.error());
    shim::wrongChannel = false;
    // A stop the driver refuses is lasting: the radio may still be on.
    shim::wrongChannel = true; shim::refuseStop = true;
    assert(!f.start(p, 15, 6) && !strcmp(f.failedCall(), "channel_check") && f.on() && f.error());
    shim::refuseStop = false; shim::wrongChannel = false;
    assert(!f.start(p, 15, 6) && !strcmp(f.failedCall(), "fixture") && f.failedErr() == ESP_ERR_INVALID_STATE);
    // A device that asks: a station on the channel, its request sent at once, no network set up.
    WifiFixture g;
    const int set = shim::configs;
    for (const Profile* q : {&profiles[312], &profiles[313]}) {
        assert(q->asks && g.start(*q, 15, 6) && g.on() && shim::channel == 6 && shim::configs == set);
        assert(shim::frameSize > 24 && shim::frame[0] == 0x40 && !memcmp(shim::frame + 10, q->wifiAddress, 6));
        assert(g.stop() && !g.on());
    }
    assert(shim::frames == 2);
    shim::failSend = 0x3002;
    assert(!g.start(profiles[312], 15, 6) && !strcmp(g.failedCall(), "esp_wifi_80211_tx") && !g.on() && !g.error());
    shim::failSend = ESP_OK;
    // Requests refused while it runs: nine in a row are borne, a good one starts the count again, and the
    // tenth in a row stops the radio with the call named. Not lasting: the next start works.
    assert(g.start(profiles[312], 15, 6) && g.on());
    shim::failSend = 0x3002;
    for (int i = 0; i < 9; ++i) shim::fire("fixture-ask");
    assert(g.on() && !g.failedCall());
    shim::failSend = ESP_OK; shim::fire("fixture-ask"); shim::failSend = 0x3002;
    for (int i = 0; i < 9; ++i) shim::fire("fixture-ask");
    assert(g.on());
    shim::fire("fixture-ask");
    assert(!g.on() && !g.error() && !strcmp(g.failedCall(), "esp_wifi_80211_tx") && g.failedErr() == 0x3002);
    shim::failSend = ESP_OK;
    assert(g.start(profiles[312], 15, 6) && !g.failedCall() && g.stop());
    std::puts("Wi-Fi fixture: country set to US once; channels 1-11, 36-48 and 149-165 start; 12, 13, radar channels and 173-177 refused before the radio; failing call named; failed start with radio off not lasting");
}
'''
with tempfile.TemporaryDirectory() as tmp:
    source = Path(tmp) / "fixture.cpp"
    source.write_text(test)
    exe = Path(tmp) / "fixture-test"
    subprocess.run(["c++", "-std=c++17", "-I", root / "tests/shim_wifi", "-I", root / "src", source, "-o", exe], check=True)
    subprocess.run([exe], check=True)

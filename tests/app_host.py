"""The app's pages on the desk: main.cpp's globals and the boards' parts as stand-ins, then the pages
themselves as main.cpp includes them. app_test.py, glossary_test.py and draw_screens.py build on this."""
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
# The settings and the pages, as main.cpp includes them.
settings = (root / "src/display_settings.h").read_text()
pages = (root / "src/app.h").read_text()
app = settings[settings.index("struct DisplaySettings"):] + "\n" + pages[pages.index("class App final"):]
prefix = r'''
#include <initializer_list>
#include "skateboard/runtime.h"
#include "skateboard/frame.h"
#include "skateboard/backlight_policy.h"
#include "skateboard/scroll.h"
#include "skateboard/settings.h"
#include "skateboard/keyboard.h"
#include "skinwalker_themes.h"
#include "trail_nav.h"
#include "pads.h"
#include "glossary_page.h"
#include "../nodes/group.h"
#include "schedule.h"
#include "receiver_result.h"
#include "bench_start.h"
static uint8_t fixtureChannel = 1;
static bool startRefused = false, failNextStart = false;
static uint32_t testToken;
static uint32_t newRunToken() { return ++testToken; }
#include <cassert>
#include <cstdio>
#include <string>
#include <vector>
using namespace skateboard;
static struct NodeStub {
    nodekit::Group group;
    NodeStub(){group.network=0x4F2A;}
    bool opened=false,stuck=false;           // stuck: the radio would not stop when told to (the controller's fault()).
    bool enabled() const {return opened;}
    bool fault() const {return stuck;}
    const char* linkLabel() const {return stuck?"RADIO FAULT":"LISTENING";}
    bool renew(){return false;}
    void enter(){opened=true;}
    void leave(){opened=false;}
    void tick(){}
} nodeController;
static Input emulatorInput;
static Schedule schedule;
static std::size_t selected = 0;
static Timing timing = Timing::Timed;
static bool radioReady = true, active = false, fault = false;
static uint32_t now = 0;
static const char* firmwareVersion() { return "TEST"; }
static void clickSound(unsigned) {}
static unsigned freeMemoryKb() { return 82; }
static uint64_t uptimeSeconds() { return 3661; }
static const char* batteryState(int,const char*) { return "NO CELL"; }
static const char* powerState() { return "USB"; }
static int batteryReading() { return -2; }
static bool batteryCharging() { return false; }
static uint32_t millis() { return now; }
struct Log { template<class... T> void printf(const char*, T...) {} };
static Log Serial;
static void radioTick(uint32_t n) {
    if (failNextStart && schedule.on(n)) {   // As radio_run.h does when the fixture's start fails, radio off.
        failNextStart = false;
        fault = startRefused = true;
        schedule.stop();
        active = false;
        return;
    }
    schedule.expire(n);
    active = schedule.on(n) && radioReady && !fault;
    if (active) {
        schedule.recordTransmission(schedule.phase(n));
        const auto variant = schedule.individual ? selected
            : schedule.timing == Timing::Slow ? familyVariant(selected, schedule.slowVariant(n))
            : transmissionProfile(selected, n - schedule.began);
        schedule.recordVariant(schedule.individual ? 0 : variantPosition(selected, variant));
    }
}
struct Sink : Display {
    bool write(Rect, const uint16_t*) override { return true; }
};
struct Strict : Painter {
    std::vector<std::string> words;
    Point guidedPoint{}, againPoint{}, nodesPoint{}, nodeStartPoint{}, nodeSwapPoint{}, nodeAddPoint{};
    void fill(Rect, uint16_t) override {}
    void text(Rect r, const char* text, uint16_t, int scale = 1) override {
        if (*text) {
            assert(r.h >= 7 * scale);
            assert(r.w >= 6 * static_cast<int>(std::strlen(text)) * scale);
        }
        words.emplace_back(text);
        if (words.back() == "GUIDED TEST") guidedPoint = {r.x+r.w/2,r.y+r.h/2};
        if (words.back() == "START") nodeStartPoint = {r.x+r.w/2,r.y+r.h/2};
        if (words.back() == "SWAP") nodeSwapPoint = {r.x+r.w/2,r.y+r.h/2};
        if (words.back() == "ADD") nodeAddPoint = {r.x+r.w/2,r.y+r.h/2};
        if (words.back() == "NODES") nodesPoint = {r.x+r.w/2,r.y+r.h/2};
        if (words.back() == "RUN AGAIN") againPoint = {r.x+r.w/2,r.y+r.h/2};
    }
};
'''


def run(main, *arguments):
    """Builds the stand-ins, the pages and `main` against the kit beside this checkout, and runs them."""
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        (path / "app.cpp").write_text(prefix + app + main)
        subprocess.run([
            "c++", "-std=c++17", "-I" + str(root / "kit/include"), "-I" + str(root / "src"),
            "-I" + str(root / "tests/shim"), str(path / "app.cpp"), *map(str, (root / "kit/src").glob("*.cpp")),
            "-o", str(path / "app-test"),
        ], check=True)
        subprocess.run([str(path / "app-test"), *map(str, arguments)], check=True)

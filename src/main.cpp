// Skinwalker is free software under the GNU General Public License, version 3, with an additional permission
// under section 7 for Espressif's compiled libraries. The terms are in LICENSE and README.md.
#include <Arduino.h>
#include <TFT_eSPI.h>
#include <BLEDevice.h>  // PlatformIO dependency discovery
#include "esp32-c5/ble_host.h"
#include <host/ble_hs_id.h>
#include <Preferences.h>
#include <optional>
#include <ESP_I2S.h>
#include <esp_app_desc.h>
#include "esp32-c5/tone_out.h"
#include <board/ws_c5_35/ws_c5_35_audio.h>
#include <board/ws_c5_35/ws_c5_35_battery.h>
#include "skateboard/runtime.h"
#include "skateboard/backlight_policy.h"
#include "skateboard/frame.h"
#include "skateboard/scroll.h"
#include "skateboard/settings.h"
#include "skateboard/keyboard.h"
#include "skinwalker_themes.h"
#include "trail_nav.h"
#include "graphics/tft_espi_display.h"
#include "boards/ws_c5_35.h"
#include "pads.h"
#include "glossary_page.h"
#include "schedule.h"
#include "bench_start.h"
#include "wifi_fixture.h"
#include "node_controller.h"
#include "receiver_result.h"
#include <esp_random.h>

#ifdef SET_LOOP_TASK_STACK_SIZE
SET_LOOP_TASK_STACK_SIZE(16*1024);
#endif

using namespace skateboard;

static TFT_eSPI tft;
static boards::WsC535 board;
static graphics::TftEsPiDisplay display(tft);
static Input emulatorInput;
// Rendering and touch share the main thread. Sample between paint/transfer chunks,
// then dispatch after the frame so drawing never changes its own input model.
static std::array<PointerEvent, 48> sampledTouches{};
static unsigned sampledCount = 0;

static void sampleTouch() {
    PointerEvent event{};
    if (!board.touchEvent(millis(), emulatorInput.generation(), event)) return;
    if (sampledCount == sampledTouches.size()) {
        sampledTouches[0] = {PointerPhase::Cancel, event.point, event.generation};
        sampledCount = 1;
    } else {
        sampledTouches[sampledCount++] = event;
    }
}

class TouchAwareDisplay final : public Display {
public:
    bool write(Rect rect, const uint16_t* pixels) override {
        for (int y = 0; y < rect.h; y += 16) {
            const int rows = std::min(16, rect.h - y);
            sampleTouch();
            if (!display.write({rect.x, rect.y + y, rect.w, rows}, pixels + y * rect.w))
                return false;
        }
        sampleTouch();
        return true;
    }
};
static TouchAwareDisplay interactiveDisplay;
static Schedule schedule;
static std::size_t selected = 0;
static Timing timing = Timing::Timed;
static bool radioReady = false, active = false, fault = false;
static bool reportedActive = false, reportedFault = false;
static unsigned reported = UINT32_MAX, transmitPhase = Schedule::idlePhase;

static WifiFixture wifiFixture;
static bool startRefused = false;    // The fault is a Wi-Fi start that failed with the radio confirmed off.
static uint8_t fixtureChannel = 1;   // The Wi-Fi channel of the run: 1 from a pad, the USB bench may pick another.
static NodeController nodeController;

#include "radio_run.h"

#include "device_info.h"

#include "display_settings.h"
#include "settings_store.h"

#include "app.h"

static App app{board.initialRotation};
static Preferences preferences;
static bool settingsUnsaved = false;
static uint32_t settingsTriedAt = 0;
constexpr uint32_t settingsRetryMs = 10000;
static bool preferencesReady;
// Whether what is kept has been read: until it has, nothing is saved over it (src/settings_store.h).
static settings_store::Keeper settingsKeeper;
static uint32_t settingsReadAt = 0;
struct UiStore {
    Preferences& p;
    // Asked of the storage itself, which tells "not there" from "could not be asked" (nodes/kept_prefs.h).
    settings_store::Look look(const char* name) {
        const auto found = nodekit::PrefStore{p, "skinwalker-ui"}.look(name);
        return found == nodekit::Look::Present ? settings_store::Look::Present
             : found == nodekit::Look::Absent ? settings_store::Look::Absent : settings_store::Look::Error;
    }
    size_t length(const char* name) { return p.getBytesLength(name); }
    size_t get(const char* name, void* out, size_t bytes) { return p.getBytes(name, out, bytes); }
    uint8_t byte(const char* name, uint8_t otherwise) { return p.getUChar(name, otherwise); }
};
static BacklightPolicy backlight;
static uint16_t strip[480*32];
static std::optional<Runtime> runtime;

extern "C" {
extern const uint16_t skinwalker_boot_landscape[], skinwalker_boot_landscape_end[];
extern const uint16_t skinwalker_boot_portrait[], skinwalker_boot_portrait_end[];
}

static void drawBootArt() {
    const auto size = board.screen();
    const bool landscape = size.width > size.height;
    const auto* pixels = landscape ? skinwalker_boot_landscape : skinwalker_boot_portrait;
    const auto* end = landscape ? skinwalker_boot_landscape_end : skinwalker_boot_portrait_end;
    const auto bytes = reinterpret_cast<uintptr_t>(end) - reinterpret_cast<uintptr_t>(pixels);
    const int rows = bytes / (size.width * sizeof(*pixels));
    tft.fillScreen(TFT_BLACK);
    display.write({0, (size.height - rows) / 2, size.width, rows}, pixels);
}

#ifndef SKINWALKER_BUILD
#define SKINWALKER_BUILD "DEV"
#endif
// What the flasher reads out of a built image before writing it: whose program, for which board, from which commit.
extern const char imageMark[];
const char imageMark[]="SKINWALKER-IMAGE kind=skinwalker build=" SKINWALKER_BUILD;

void setup() {
    Serial.begin(115200);
    Serial.setTxTimeoutMs(0);
    Serial.println(imageMark);
    if (!board.begin()) {
        Serial.println("EMU,board=0");
        return;
    }
    // One full raster pass avoids replaying every glyph for each 32-row strip.
    app.sampleDuringGridPaint(sampleTouch);
    setDragGainPercent(250);
    const auto panel = board.initialScreen;
    const size_t pixels = size_t(panel.width) * panel.height;
    auto* frame = static_cast<uint16_t*>(ps_malloc(pixels * sizeof(uint16_t)));
    runtime.emplace(app, panel, frame ? frame : strip, frame ? pixels : std::size(strip),
                    frame ? std::max(panel.width, panel.height) : 32);
    Serial.printf("EMU,full_frame=%d\n", frame != nullptr);
    WsC5_35::Battery::begin();
    using namespace WsC5_35;
    platform::esp32c5::ToneOutConfig audio{Audio::BCLK, Audio::LRCK, Audio::DOUT, Audio::MCLK, Audio::SAMPLE_RATE};
    audioReady = platform::esp32c5::ToneOut::begin(audio) && Audio::begin(0xE0);
    // The storage is asked for more than once: a start that could not open it would otherwise save nothing all day.
    for (int tries = 0; tries < 3 && !(preferencesReady = preferences.begin("skinwalker-ui")); ++tries) delay(20);
    nodeController.load();
    // How the kept node link read at this start, for a listener on USB: neither the number nor the key is said.
    Serial.printf("NODES,kept_fault=%d,network=%d\n", int(nodeController.keptFault), int(nodeController.group.network != 0));
    settingsKeeper.atStart = app.displaySettings();
    settingsReadAt = millis();
    if (!preferencesReady) Serial.println("SETTINGS,read=not_open");
    if (preferencesReady) {
        DisplaySettings saved;
        UiStore store{preferences};
        const auto read = settings_store::read(store, saved);
        if (read == settings_store::Read::Loaded || read == settings_store::Read::Moved) app.loadSettings(saved);
        // What an earlier build kept is kept again under this build's name, by the one write a change makes.
        if (read == settings_store::Read::Moved) { settingsUnsaved = true; settingsTriedAt = millis() - settingsRetryMs; }
        // A read the storage could not make is not "nothing kept": it is made again before anything is saved.
        settingsKeeper.known = read != settings_store::Read::Unreadable;
        Serial.printf("SETTINGS,read=%d\n", int(read));
#ifdef SKINWALKER_SELECT_SIGNAL_TRAIL_ONCE
        if (settingsKeeper.known && !preferences.getBool("trail-applied", false)) {
            auto selectedSettings = app.displaySettings();
            selectedSettings.theme = signalTrailIndex;
            if (preferences.putBytes(settings_store::name, &selectedSettings, sizeof selectedSettings) == sizeof selectedSettings) {
                app.loadSettings(selectedSettings);
                preferences.putBool("trail-applied", true);
            }
        }
#endif
    }
    board.rotate(app.displaySettings().rotation);
    display.begin(board.rotation(), board.inverted);
    board.brightness(app.displaySettings().brightness);
    drawBootArt();
    const uint32_t bootArtStart = millis();
    app.saveFault = !settingsKeeper.known;
    radioReady = platform::esp32c5::beginBleHost();
    nodeController.hostReady = radioReady;
    const uint32_t shownMs = millis() - bootArtStart;
    if (shownMs < 2000) delay(2000 - shownMs);
    app.tick(millis());
    if (board.screen().width != runtime->size().width)
        runtime->resize(board.screen());
    else
        runtime->start();
    Serial.printf("EMU,theme=%s\n", skinwalkerThemes[app.displaySettings().theme].id);
    Serial.printf("EMU,ready=%d,synthetic=1\n", radioReady);
}

#include "serial_commands.h"

void loop() {
    if (!runtime || !runtime->running()) {
        delay(10);
        return;
    }
    const auto now = millis();
    // Heartbeat, counts only: shows over USB whether this loop is still turning, how long its
    // slowest turn took, and whether touches arrive and reach the page, when the screen seems frozen.
    static uint32_t beat = 0, beatAt = 0, loops = 0, worstMs = 0, lastLoop = 0, touches = 0, delivered = 0;
    if (lastLoop) worstMs = std::max<uint32_t>(worstMs, now - lastLoop);
    lastLoop = now;
    ++loops;
    if (now - beatAt >= 5000) {
        Serial.printf("EMU,beat=%lu,loops=%lu,worst_ms=%lu,touch=%lu,delivered=%lu,busy=%u,input_ready=%u\n",
                      static_cast<unsigned long>(++beat), static_cast<unsigned long>(loops),
                      static_cast<unsigned long>(worstMs), static_cast<unsigned long>(touches),
                      static_cast<unsigned long>(delivered), unsigned(runtime->busy()), unsigned(runtime->inputReady()));
        beatAt = now;
        loops = worstMs = touches = delivered = 0;
    }
    radioTick(now);
    readReceiverResult();
    nodeController.tick();
    sampleTouch();
    for (unsigned i = 0; i < sampledCount; ++i) {
        const auto event = sampledTouches[i];
        ++touches;
        if (!backlight.pointer(event.phase, now)) {
            ++delivered;
            runtime->pointer(event);
        }
    }
    sampledCount = 0;
    const auto& settings = app.displaySettings();
    if (app.takeSettingsReset()) settingsKeeper.confirmReset();
    const bool edited = app.takeSettingsChange();
    if (edited) {
        if (settings.rotation != board.rotation()) {
            board.rotate(settings.rotation);
            display.rotate(board.rotation());
            runtime->resize(board.screen());
        }
        settingsUnsaved = true;
        settingsTriedAt = now - settingsRetryMs;
    }
    // What is kept could not be read at the start. It is asked for again every ten seconds, and at once when a
    // setting is changed. Only a confirmed reset can replace settings we still cannot read.
    if (!settingsKeeper.known && (now - settingsReadAt >= settingsRetryMs || edited)) {
        settingsReadAt = now;
        if (!preferencesReady) preferencesReady = preferences.begin("skinwalker-ui");
        UiStore store{preferences};
        DisplaySettings merged;
        const auto step = settings_store::retry(preferencesReady ? &store : nullptr, settingsKeeper, settings, merged);
        if (step == settings_store::Step::Apply) {
            app.loadSettings(merged);                 // What was kept, with whatever was changed on the screen since.
            (void)app.takeSettingsChange();
            if (settings.rotation != board.rotation()) {
                board.rotate(settings.rotation);
                display.rotate(board.rotation());
                runtime->resize(board.screen());
            }
            settingsUnsaved = true;
            settingsTriedAt = now - settingsRetryMs;
        }
        Serial.printf("SETTINGS,read_again=%d,tries=%u,known=%d\n", int(step), unsigned(settingsKeeper.tries), int(settingsKeeper.known));
    }
    // Saved means the write was taken. A refused one is tried again, not forgotten: the setting on the screen
    // would otherwise be gone at the next power-on with nothing having said so.
    if (settingsUnsaved && settingsKeeper.known && now - settingsTriedAt >= settingsRetryMs) {
        settingsTriedAt = now;
        if (!preferencesReady) preferencesReady = preferences.begin("skinwalker-ui");     // It would not open at the start: asked again.
        settingsUnsaved = !preferencesReady || preferences.putBytes(settings_store::name, &settings, sizeof settings) != sizeof settings;
        if (settingsUnsaved) Serial.println("SETTINGS,save=refused,retry_s=10");
    }
    app.saveFault = !settingsKeeper.known || settingsUnsaved;
    const bool running = schedule.running || active || nodeController.group.phase != nodekit::Group::Idle;
    backlight.after(running ? 0 : app.dimAfterMs());
    if (running) backlight.wake(now);
    static bool revealed = false;
    static uint8_t lastBrightness = 0;
    revealed |= runtime->step(millis(), interactiveDisplay).reveal;
    const uint8_t level = backlight.level(now, settings.brightness);
    if (revealed && level != lastBrightness) {
        board.brightness(level);
        lastBrightness = level;
    }
    delay(1);
}

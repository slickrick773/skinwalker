#!/usr/bin/env python3
"""Draws the release's screenshots and its short walkthrough film on the desk.

  python3 tools/release_screens.py                 everything, into the release's folder under docs/releases
  python3 tools/release_screens.py --out <folder>  somewhere else
  python3 tools/release_screens.py --no-film       the pictures and sheets only
  python3 tools/release_screens.py --work <folder> keep the build and the raw frames there

The pages are the board's own: src/app.h compiled against the kit with the stand-ins of
tests/app_host.py, tapped and dragged as a finger would, and painted into memory. Nothing here
opens a port or a radio, and the readings are the stand-ins' (USB power, no cell, no nodes).
The one stand-in changed is the version, which says the release's number instead of TEST; a
board adds the first bytes of its image's hash after it.

Theme SIGNAL TRAIL, ADULT TOYS off, everything on its side at 480x320, and the landing page
and one family upright as well. The film is those frames twice the size with every pixel
doubled, no sound. PNGs are written with zlib; ffmpeg (on the path, or FFMPEG=) makes the
film and the GIF.
"""
from pathlib import Path
import argparse
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
import app_host  # noqa: E402

VERSION = (ROOT / "src/version.h").read_text().split('"')[1]

# Picture in the release folder, the frame it is, what it shows.
PICTURES = [
    ("01-landing", "side/landing", "Landing page: TRACKERS, one pad a family, the five places below"),
    ("01-landing-portrait", "upright/landing", "The same, upright"),
    ("02-family", "side/family", "A family opened (TILE): one pad a signal"),
    ("02-family-portrait", "upright/family", "The same, upright"),
    ("02-landing-cameras", "side/landing-cameras", "Another place: CAMERAS"),
    ("02-family-cameras", "side/family-cameras", "A larger family opened (DASH CAM)"),
    ("08-cameras-new", "side/cameras-new", "CAMERAS at its end: the pads v0.3.0 added"),
    ("08-family-tattile", "side/family-tattile", "A new family opened (TATTILE 1-24)"),
    ("08-fleet-new", "side/fleet-new", "FLEET at its end: the pads v0.3.0 added"),
    ("03-run-timed", "side/run-003", "A signal running, TIMED: TRANSMITTING, window 1 of 6, time left"),
    ("03-run-quiet", "side/run-018", "The same run in its quiet window"),
    ("03-run-12min", "side/run-12min", "A family pad running at 12 MIN, from the grid"),
    ("04-guided-pick", "side/guided-pick", "Guided test: PICK TEST"),
    ("04-guided-run", "side/guided-run", "Guided test running"),
    ("04-guided-results", "side/guided-results", "Guided test: RESULTS, opened by the run's end"),
    ("04-guided-results-2", "side/guided-results-2", "RESULTS dragged to its end: RUN AGAIN"),
    ("05-settings-screen", "side/settings-screen", "SETTINGS, SCREEN"),
    ("05-settings-signals", "side/settings-signals", "SETTINGS, SIGNALS"),
    ("05-settings-signals-2", "side/settings-signals-2", "SIGNALS dragged to its end: ADULT TOYS off, GUIDED TEST"),
    ("05-settings-device", "side/settings-device", "SETTINGS, DEVICE"),
    ("05-settings-device-2", "side/settings-device-2", "DEVICE dragged to its end: NODES, GLOSSARY"),
    ("06-glossary-list", "side/glossary-list", "GLOSSARY: the list, PADS"),
    ("06-glossary-entry", "side/glossary-entry", "GLOSSARY: one entry (TILE)"),
    ("07-nodes", "side/nodes", "NODES, with no node in range"),
    ("07-status", "side/status", "STATUS"),
]
# Three in a row, for the release page.
SHEETS = {
    "sheet-1": ["side/landing", "side/run-003", "side/guided-results"],
    "sheet-2": ["side/settings-signals", "side/glossary-list", "side/glossary-entry"],
    "sheet-3": ["side/cameras-new", "side/family-tattile", "side/fleet-new"],
}
# The film is the frames named cut-NNN-MMMM, in order, each held MMMM ms.

HOST = r'''
#include <fstream>
#include <memory>
static std::string folder;
// One handheld on the desk, a finger, and a clock.
struct Desk {
    Size size;
    std::unique_ptr<App> held;
    const Point chip{15, 15};
    explicit Desk(Size s) : size(s) {
        now = 0; schedule = {}; active = fault = false; selected = 0; timing = Timing::Timed;
        radioReady = true; testToken = 0; fixtureChannel = 1;
        nodeController = {};
        emulatorInput.reset();
        held = std::make_unique<App>(uint8_t(size.width > size.height));
        app().tick(0);
    }
    App& app() { return *held; }
    void shot(const char* name) {
        std::vector<uint16_t> pixels(std::size_t(size.width) * size.height);
        RasterPainter painter(pixels.data(), size.width, 0, size.height);
        app().paint(painter, size, app().theme());
        std::ofstream out(folder + (size.width > size.height ? "/side/" : "/upright/") + name + ".raw", std::ios::binary);
        const uint16_t dims[]{uint16_t(size.width), uint16_t(size.height)};
        out.write(reinterpret_cast<const char*>(dims), 4);
        out.write(reinterpret_cast<const char*>(pixels.data()), std::streamsize(pixels.size() * 2));
        assert(out.good());
    }
    void tap(Point p) {
        for (auto phase : {PointerPhase::Down, PointerPhase::Up})
            if (const Action a = app().dispatch({phase, p, app().generation()}, true)) app().perform(a);
        app().tick(now);
    }
    void drag(int by) {
        const int from = by < 0 ? size.height - 70 : 110;
        for (auto step : {std::pair<PointerPhase,int>{PointerPhase::Down, 0}, {PointerPhase::Move, by / 2}, {PointerPhase::Move, by}, {PointerPhase::Up, by}})
            if (const Action a = app().dispatch({step.first, {65, from + step.second}, app().generation()}, true)) app().perform(a);
        app().tick(now);
    }
    // The clock, in quarter seconds, as the board's loop would see it.
    void pass(uint32_t ms) {
        for (uint32_t done = 0; done < ms; done += 250) { now += 250; radioTick(now); app().tick(now); }
    }
    // Where a word is on the page; nowhere when it is not in sight.
    Point seen(const char* text) {
        struct Find : Painter {
            const char* want; Point at{};
            void fill(Rect, uint16_t) override {}
            void text(Rect r, const char* s, uint16_t, int) override { if (!std::strcmp(s, want)) at = {r.x + r.w / 2, r.y + r.h / 2}; }
        } find;
        find.want = text;
        app().paint(find, size, app().theme());
        return find.at.y < size.height - 8 ? find.at : Point{};
    }
    // Drag until the word is in sight.
    Point look(const char* text) {
        for (int i = 0; i < 80 && !seen(text).x; ++i) drag(-40);
        for (int i = 0; i < 80 && !seen(text).x; ++i) drag(40);
        if (!seen(text).x) std::printf("not on the page: %s\n", text);
        assert(seen(text).x);
        return seen(text);
    }
    void word(const char* text) { tap(look(text)); }
    // A pad by its signal's number: the part that runs it, or its OPEN strip.
    Rect pad(unsigned id, bool strip) {
        const auto hits = app().hits(size);
        for (int y = 44; y < size.height; ++y)
            for (int x = 0; x < size.width; ++x) {
                const auto* hit = hits.find({x, y});
                if (!hit || !hit->enabled || hit->identity != id) continue;
                const auto* below = hits.find({hit->rect.x + hit->rect.w / 2, hit->rect.y + hit->rect.h});
                const bool twoParts = below && below != hit && below->identity == id;
                if (!strip) return hit->rect;
                if (twoParts) return below->rect;
            }
        return {};
    }
    void press(unsigned id, bool strip = false) {
        const int whole = strip ? 30 : ProfilePads::lowest - 30;
        for (int i = 0; i < 80 && pad(id, strip).h < std::min(whole, 44); ++i) drag(-40);
        const Rect r = pad(id, strip);
        assert(r.h >= 30);
        tap({r.x + r.w / 2, r.y + r.h / 2});
    }
    void place(unsigned i) { const auto r = navBarItemBounds(size, ProfilePads::categoryCount, i); tap({r.x + r.w / 2, r.y + r.h / 2}); }
    void tab(unsigned i) { tap({size.width * int(2 * i + 1) / 6, 60}); }
};

int main(int, char** argv) {
    folder = argv[1];
    const unsigned family = 3, signal = 3;       // TILE, and its first signal.
    assert(skinwalkerThemes[signalTrailIndex].theme && signalTrailIndex == 0);
    for (const Size size : {Size{480, 320}, Size{320, 480}}) {
        // The walk the film takes: on its side, then upright (the film for a phone's screen).
        Desk d{size};
        char name[32];
        assert(d.app().displaySettings().theme == signalTrailIndex && !d.app().displaySettings().toys);
        d.shot("landing");
        d.press(family, true);
        d.shot("family");
        d.press(signal);                         // One signal, by itself: TIMED, three minutes.
        assert(schedule.running && schedule.individual && schedule.timing == Timing::Timed);
        const uint32_t began = now;
        const auto at = [&](unsigned second, const char* stem) {
            assert(now <= began + second * 1000);
            d.pass(began + second * 1000 - now);
            std::snprintf(name, sizeof name, "%s-%03u", stem, second);
            d.shot(name);
        };
        for (unsigned s : {0u, 1u, 2u, 3u, 4u, 5u, 15u, 16u, 17u, 18u, 177u, 178u, 179u}) {
            at(s, "run");
            assert(schedule.running && active == (s < 15));
        }
        d.pass(1000);                            // The end: nobody touched it.
        assert(!schedule.running && !active);
        d.shot("run-done");
        d.tap(d.chip);                           // Back to the pads.
        assert(d.seen("FIND MY").x);

        d.tap(d.chip);                           // The menu.
        d.tab(1);
        d.shot("settings-signals");
        d.look("GUIDED TEST");
        assert(d.seen("ADULT TOYS").x);
        d.shot("settings-signals-2");
        d.word("GUIDED TEST");
        assert(d.seen("PICK TEST").x);
        d.shot("guided-pick");
        d.press(family);                         // The whole family this time.
        assert(schedule.running && !schedule.individual);
        const uint32_t guided = now;
        for (unsigned s : {1u, 2u, 3u}) {
            d.pass(guided + s * 1000 - now);
            std::snprintf(name, sizeof name, "guided-run-%03u", s);
            d.shot(name);
        }
        d.shot("guided-run");
        d.pass(guided + 180000 - now);
        assert(!schedule.running && d.seen("RESULTS").x);
        d.shot("guided-results");
        d.look("RUN AGAIN");
        d.shot("guided-results-2");
        d.tap(d.chip);                           // Back to SIGNALS.
        assert(d.seen("TIMING").x);
        d.tab(2);
        d.shot("settings-device");
        d.look("GLOSSARY");
        d.shot("settings-device-2");
        d.word("GLOSSARY");
        assert(d.app().route() == 3);
        d.shot("glossary-list");
        d.word("TILE");
        assert(d.app().route() == 4);
        d.shot("glossary-entry");
        d.tap(d.chip); d.tap(d.chip);            // The list, then DEVICE.
        d.tab(0);
        assert(d.seen("BRIGHTNESS").x);
        d.shot("settings-screen");
        assert(d.app().displaySettings().theme == signalTrailIndex && !d.app().displaySettings().toys);
    }
    {
        // 12 MIN: a family pad from the grid.
        Desk d{{480, 320}};
        d.tap(d.chip); d.tab(1);
        d.word("TIMING"); d.word("TIMING");
        assert(timing == Timing::Presence && d.seen("12 MIN").x);
        d.tap(d.chip);
        d.press(family);
        assert(schedule.running && schedule.timing == Timing::Presence);
        d.pass(4000);
        d.shot("run-12min");
    }
    {
        // STATUS from the battery mark, NODES from the nodes mark beside it.
        Desk d{{480, 320}};
        d.tap({d.size.width - 18, 16});
        d.pass(1000);
        assert(d.seen("UPTIME").x);
        d.shot("status");
        d.tap(d.chip);
        const auto hits = d.app().hits(d.size);
        const Action battery = hits.at({d.size.width - 18, 16});
        Point nodes{};
        for (int x = d.size.width - 18; x > d.size.width / 2 && !nodes.x; --x)
            if (const Action a = hits.at({x, 16}); a && a != battery) nodes = {x, 16};
        assert(nodes.x);
        d.tap(nodes);
        d.pass(1000);
        assert(nodeController.enabled() && d.seen("NODE LINK").x);
        d.shot("nodes");
    }
    {
        // Another place, and a larger family in it: DASH CAM.
        Desk d{{480, 320}};
        d.place(ProfilePads::Cameras);
        assert(d.seen("CAM GLASSES").x || d.seen("BODYWORN").x || d.seen("AXON").x);
        d.shot("landing-cameras");
        d.press(145, true);
        assert(d.seen("DASH CAM").x);
        d.shot("family-cameras");
    }
    for (const Size size : {Size{480, 320}, Size{320, 480}}) {
        // What v0.3.0 added, at the end of two places: the new pads of CAMERAS, one of them opened, and of FLEET.
        {
            Desk d{size};
            d.place(ProfilePads::Cameras);
            for (int i = 0; i < 80 && d.pad(366, true).h < 30; ++i) d.drag(-40);
            assert(d.pad(366, true).h >= 30);
            d.shot("cameras-new");
            d.press(342, true);
            d.shot("family-tattile");
        }
        {
            Desk d{size};
            d.place(ProfilePads::Fleet);
            for (int i = 0; i < 80 && d.pad(341, false).h < 44; ++i) d.drag(-40);
            assert(d.pad(341, false).h >= 44);
            d.shot("fleet-new");
        }
    }
    for (const Size size : {Size{480, 320}, Size{320, 480}}) {
        // The film: a quick cut through the pads worth seeing. Each frame's name ends in how long it is held, in ms.
        Desk d{size};
        unsigned n = 0;
        char name[32];
        const auto cut = [&](unsigned ms) { std::snprintf(name, sizeof name, "cut-%03u-%04u", n++, ms); d.shot(name); };
        const auto run = [&](unsigned id, unsigned seconds) {
            d.press(id);
            assert(schedule.running);
            for (unsigned s = 0; s < seconds; ++s) { cut(350); d.pass(1000); }
            d.press(id);
            assert(!schedule.running);
        };
        const auto roll = [&](unsigned id) {       // Down the page to a pad, a frame a step.
            for (int i = 0; i < 80 && d.pad(id, false).h < 44; ++i) { d.drag(-40); cut(70); }
            assert(d.pad(id, false).h >= 44);
        };
        cut(900);
        d.place(ProfilePads::Hacker);
        cut(700);
        run(319, 4);                               // PWNAGOTCHI
        run(320, 3);                               // EVIL TWIN
        d.place(ProfilePads::Cameras);
        cut(500);
        roll(333);                                 // To the end: SPY CAMERA.
        cut(500);
        d.press(342, true);                        // TATTILE 1-24 opened.
        cut(800);
        d.tap(d.chip);
        d.place(ProfilePads::Field);
        cut(500);
        d.press(28, true);                         // DRONE ID opened, and one of them played.
        cut(600);
        run(28, 3);
        d.tap(d.chip);
        d.place(ProfilePads::Fleet);
        cut(400);
        roll(341);
        cut(500);
        d.tap(d.chip); d.tab(2);                   // The glossary's page for PWNAGOTCHI.
        d.word("GLOSSARY");
        d.word("PWNAGOTCHI");
        assert(d.app().route() == 4);
        cut(2200);
        d.tap(d.chip); d.tap(d.chip); d.tap(d.chip);
        d.place(ProfilePads::Hacker);
        for (int k = 0; k < 6; ++k) {              // Six of the colour themes on one page.
            d.tap(d.chip); d.tab(0);
            d.word("THEME");
            d.tap(d.chip);
            cut(450);
        }
        cut(1000);
    }
}
'''


def build(work):
    """The board's pages and the desk above, compiled; its frames written under `work`."""
    stand_ins = app_host.prefix.replace('return "TEST"', 'return "%s"' % VERSION)
    assert stand_ins != app_host.prefix, "the version stand-in moved"
    for way in ("side", "upright"):
        (work / "raw" / way).mkdir(parents=True, exist_ok=True)
    source = work / "release_screens.cpp"
    source.write_text(stand_ins + app_host.app + HOST)
    subprocess.run(["c++", "-std=c++17", "-I" + str(ROOT / "kit/include"), "-I" + str(ROOT / "src"),
                    "-I" + str(ROOT / "tests/shim"), str(source), *map(str, sorted((ROOT / "kit/src").glob("*.cpp"))),
                    "-o", str(work / "release-screens")], check=True)
    subprocess.run([str(work / "release-screens"), str(work / "raw")], check=True)
    return {way + "/" + raw.stem: picture(raw.read_bytes())
            for way in ("side", "upright") for raw in sorted((work / "raw" / way).glob("*.raw"))}


def picture(raw):
    """A frame as (width, height, RGB bytes)."""
    width, height = struct.unpack("<HH", raw[:4])
    rgb = bytearray(width * height * 3)
    for i, p in enumerate(struct.unpack("<%dH" % (width * height), raw[4:])):
        r, g, b = p >> 11, p >> 5 & 63, p & 31
        rgb[3 * i:3 * i + 3] = bytes((r << 3 | r >> 2, g << 2 | g >> 4, b << 3 | b >> 2))
    return width, height, bytes(rgb)


def png(page, path):
    width, height, rgb = page
    chunk = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    rows = b"".join(b"\0" + rgb[y * width * 3:(y + 1) * width * 3] for y in range(height))
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)) +
                     chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))


def sheet(pages):
    """Pages of one size in a row, edge to edge."""
    width, height = pages[0][0], pages[0][1]
    assert all(p[:2] == (width, height) for p in pages)
    rows = [b"".join(p[2][y * width * 3:(y + 1) * width * 3] for p in pages) for y in range(height)]
    return len(pages) * width, height, b"".join(rows)


def film(pages, out, ffmpeg, upright=False):
    """The walk as H.264 at twice the size, and as a GIF at the board's own. Upright: the same walk
    drawn upright, three times the size in the middle of 1080x1920, for a phone held upright."""
    way = "upright/" if upright else "side/"
    stills = [(pages[name], int(name[-4:]) / 1000.0) for name in sorted(pages) if name.startswith(way + "cut-")]
    width, height = stills[0][0][:2]

    def encode(rate, arguments, target):
        run = subprocess.Popen([ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                                "-video_size", "%dx%d" % (width, height), "-framerate", str(rate), "-i", "-",
                                *arguments, str(target)], stdin=subprocess.PIPE)
        for page, seconds in stills:
            run.stdin.write(page[2] * round(seconds * rate))
        run.stdin.close()
        if run.wait():
            raise SystemExit("ffmpeg failed on " + target.name)

    mp4 = out / ("skinwalker-%s%s.mp4" % (VERSION, "-portrait" if upright else ""))
    shape = ("scale=%d:%d:flags=neighbor,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:black" % (3 * width, 3 * height) if upright
             else "scale=%d:%d:flags=neighbor" % (2 * width, 2 * height))
    encode(30, ["-vf", shape, "-an", "-c:v", "libx264", "-preset", "slow",
                "-crf", "12", "-pix_fmt", "yuv420p", "-r", "30", "-movflags", "+faststart",
                "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:v", "+bitexact"], mp4)
    if upright:
        return mp4, None, sum(seconds for _, seconds in stills)
    gif = out / ("skinwalker-%s.gif" % VERSION)
    encode(12, ["-filter_complex", "split[a][b];[a]palettegen=stats_mode=full[p];[b][p]paletteuse=dither=none",
                "-map_metadata", "-1", "-fflags", "+bitexact"], gif)
    return mp4, gif, sum(seconds for _, seconds in stills)


def main():
    options = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    options.add_argument("--out", type=Path, default=ROOT / "docs/releases" / ("v" + VERSION))
    options.add_argument("--work", type=Path, help="where to build and keep the raw frames (default: a temporary folder)")
    options.add_argument("--no-film", action="store_true")
    chosen = options.parse_args()
    chosen.out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        work = chosen.work or Path(tmp)
        work.mkdir(parents=True, exist_ok=True)
        pages = build(work)
    for name, frame, _ in PICTURES:
        png(pages[frame], chosen.out / (name + ".png"))
    for name, frames in SHEETS.items():
        png(sheet([pages[f] for f in frames]), chosen.out / (name + ".png"))
    print("drawn: %d pictures and %d sheets in %s" % (len(PICTURES), len(SHEETS), chosen.out))
    if chosen.no_film:
        return
    ffmpeg = os.environ.get("FFMPEG") or shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
    mp4, gif, seconds = film(pages, chosen.out, ffmpeg)
    print("film: %s and %s, %.1f s" % (mp4.name, gif.name, seconds))
    tall, _, seconds = film(pages, chosen.out, ffmpeg, upright=True)
    print("film, upright: %s, %.1f s" % (tall.name, seconds))


if __name__ == "__main__":
    main()

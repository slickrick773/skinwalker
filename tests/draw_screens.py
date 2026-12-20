"""Draws the handheld's pages on the desk, as the board's own code paints them, to PNG files.

    python3 tests/draw_screens.py <folder> [theme number]

Upright and on its side, at full text size. Made-up readings; nothing here opens a port or a radio.
"""
from pathlib import Path
import struct
import sys
import tempfile
import zlib

import app_host

sheets = {
    "pads": ["home-trackers", "home-hacker", "home-cameras", "home-field", "home-fleet", "home-fleet-down",
             "home-opened", "opened-running", "running", "running-quiet", "guided-pick", "guided-results", "guided-results-down", "status"],
    "settings": ["settings-screen", "settings-signals", "settings-signals-down", "settings-device",
                 "settings-device-down", "last-run", "nodes", "nodes-down"],
    "glossary": ["list-pads", "list-makers", "list-terms", "list-lore", "read-how", "read-glasses", "read-vehicle-router",
                 "read-wi-fi-traffic", "read-gamber-johnson", "read-kymeta", "read-flock", "read-hytera", "read-skinwalker", "read-node",
                 "read-rats", "read-tape"],
}

main = r'''
#include <fstream>
struct Shot {
    App& app; Size size; std::string folder;
    void operator()(const char* name) {
        std::vector<uint16_t> pixels(size_t(size.width) * size.height);
        RasterPainter painter(pixels.data(), size.width, 0, size.height);
        app.paint(painter, size, app.theme());
        std::ofstream out(folder + "/" + name + (size.width > size.height ? "-side" : "-upright") + ".raw", std::ios::binary);
        const uint16_t dims[]{uint16_t(size.width), uint16_t(size.height)};
        out.write(reinterpret_cast<const char*>(dims), 4);
        out.write(reinterpret_cast<const char*>(pixels.data()), std::streamsize(pixels.size() * 2));
    }
};
int main(int argc, char** argv) {
    for (Size size : {Size{320,480}, Size{480,320}}) {
        now = 0; schedule = {}; active = fault = false; selected = 0; timing = Timing::Timed;
        nodeController = {};
        emulatorInput.reset();
        App app{uint8_t(size.width > size.height)};
        if (argc > 2) { auto s = app.displaySettings(); s.theme = uint8_t(std::atoi(argv[2])); app.loadSettings(s); }
        app.tick(0);
        Shot shot{app, size, argv[1]};
        const auto tap = [&](Point p) {
            for (auto phase : {PointerPhase::Down, PointerPhase::Up})
                if (const Action a = app.dispatch({phase, p, app.generation()}, true)) app.perform(a);
            app.tick(now);
        };
        const auto drag = [&](int by) {
            const int from = by < 0 ? size.height - 70 : 110;
            for (auto step : {std::pair<PointerPhase,int>{PointerPhase::Down, 0}, {PointerPhase::Move, by / 2}, {PointerPhase::Move, by}, {PointerPhase::Up, by}})
                if (const Action a = app.dispatch({step.first, {65, from + step.second}, app.generation()}, true)) app.perform(a);
            app.tick(now);
        };
        const auto place = [&](unsigned i) { const auto r = navBarItemBounds(size, 5, i); tap({r.x + r.w / 2, r.y + r.h / 2}); };
        const Point chip{15, 15};
        // Where a word is on the page, to tap it.
        const auto word = [&](const char* text) {
            struct Find : Painter {
                const char* want; Point at{};
                void fill(Rect, uint16_t) override {}
                void text(Rect r, const char* s, uint16_t, int) override { if (!std::strcmp(s, want)) at = {r.x + r.w / 2, r.y + r.h / 2}; }
            } find;
            find.want = text;
            const auto there = [&] { find.at = {}; app.paint(find, size, app.theme()); return find.at.x && find.at.y < size.height - 8; };
            for (int i = 0; i < 80 && !there(); ++i) drag(-40);
            for (int i = 0; i < 80 && !there(); ++i) drag(40);
            if (!there()) std::printf("not on the page: %s\n", text);
            assert(there());
            tap(find.at);
        };
        // The same word is on several pads (every family of three says OPEN 3): the one nearest the pad named.
        const auto wordBy = [&](const char* text, const char* pad) {
            struct Find : Painter {
                const char *want, *by; Point at[16]{}, pad{}; int count = 0;
                void fill(Rect, uint16_t) override {}
                void text(Rect r, const char* s, uint16_t, int) override {
                    const Point here{r.x + r.w / 2, r.y + r.h / 2};
                    if (!std::strcmp(s, by)) pad = here;
                    if (!std::strcmp(s, want) && count < 16) at[count++] = here;
                }
            } find;
            find.want = text; find.by = pad;
            const auto there = [&] { find.count = 0; find.pad = {}; app.paint(find, size, app.theme()); return find.count && find.pad.x; };
            for (int i = 0; i < 80 && !there(); ++i) drag(-40);
            for (int i = 0; i < 80 && !there(); ++i) drag(40);
            if (!there()) std::printf("not on the page: %s by %s\n", text, pad);
            assert(there());
            Point best = find.at[0]; long least = -1;
            for (int i = 0; i < find.count; ++i) {
                const long dx = find.at[i].x - find.pad.x, dy = find.at[i].y - find.pad.y, d = dx * dx + dy * dy;
                if (least < 0 || d < least) { least = d; best = find.at[i]; }
            }
            tap(best);
        };
        app.saveFault=true;app.refresh(now);shot("save-fault");
        app.saveFault=false;nodeController.stuck=true;app.refresh(now);shot("radio-fault");
        nodeController.stuck=false;app.refresh(now);
        static constexpr const char* homes[]{"home-trackers", "home-hacker", "home-cameras", "home-field", "home-fleet"};
        for (unsigned i = 0; i < 5; ++i) { place(i); shot(homes[i]); }
        drag(-140); shot("home-fleet-down");
        place(0);
        wordBy("OPEN 3", "TILE");                      // TILE's OPEN strip, not another family's.
        shot("home-opened");
        word("TILE FEEC"); now += 1000; radioTick(now); app.tick(now); shot("opened-running");
        word("STOP"); now += 1000; radioTick(now); app.tick(now); tap(chip);
        place(1); place(0);
        word("TILE"); now += 3000; radioTick(now); app.tick(now); shot("running");
        now += 13000; radioTick(now); app.tick(now); shot("running-quiet");
        app.perform(2);
        tap(chip); shot("settings-screen");
        tap({size.width / 2, 60}); shot("settings-signals");
        drag(-140); shot("settings-signals-down");
        tap({size.width * 5 / 6, 60}); shot("settings-device");
        drag(-140); shot("settings-device-down");
        tap({size.width / 2, 60}); word("VIEW"); shot("last-run"); tap(chip); tap(chip);
        tap({size.width - 18, 16}); app.tick(now + 1000); shot("status"); tap(chip);
        tap(chip); tap({size.width * 5 / 6, 60}); drag(-140); word("NODES"); shot("nodes"); drag(-140); shot("nodes-down"); tap(chip); tap(chip);
        tap(chip); tap({size.width / 2, 60}); word("GUIDED TEST"); shot("guided-pick");
        word("TILE"); now += 200000; radioTick(now); app.tick(now); shot("guided-results"); drag(-140); shot("guided-results-down");
        tap(chip); tap(chip); tap(chip);
        while (app.route() != 1) tap(chip);
        tap(chip); word("DEVICE"); word("GLOSSARY");
        static constexpr std::pair<const char*, const char*> parts[]{{"PADS", "list-pads"}, {"MAKERS", "list-makers"}, {"TERMS", "list-terms"}, {"LORE", "list-lore"}};
        static constexpr std::array<const char*, 3> entries[]{
            {"PADS", "HOW TO READ THIS", "read-how"}, {"PADS", "GLASSES", "read-glasses"}, {"PADS", "VEHICLE ROUTER", "read-vehicle-router"},
            {"PADS", "WI-FI TRAFFIC", "read-wi-fi-traffic"}, {"MAKERS", "FLOCK SAFETY", "read-flock"}, {"MAKERS", "GAMBER-JOHNSON", "read-gamber-johnson"},
            {"MAKERS", "HYTERA", "read-hytera"}, {"MAKERS", "KYMETA", "read-kymeta"}, {"TERMS", "NODE", "read-node"}, {"TERMS", "SKINWALKER", "read-skinwalker"},
            {"LORE", "RATS", "read-rats"}, {"LORE", "THE WRONG TAPE", "read-tape"}};
        for (const auto& part : parts) { word(part.first); shot(part.second); }
        for (const auto& e : entries) { word(e[0]); word(e[1]); assert(app.route() == 4); shot(e[2]); tap(chip); }
    }
}
'''


def picture(raw):
    """A page as (width, rows of RGB bytes)."""
    width, height = struct.unpack("<HH", raw[:4])
    pixels = struct.unpack("<%dH" % (width * height), raw[4:])
    rows = []
    for y in range(height):
        row = bytearray()
        for p in pixels[y * width:(y + 1) * width]:
            r, g, b = p >> 11, p >> 5 & 63, p & 31
            row += bytes((r << 3 | r >> 2, g << 2 | g >> 4, b << 3 | b >> 2))
        rows.append(bytes(row))
    return width, rows


def png(page, path):
    width, rows = page
    chunk = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, len(rows), 8, 2, 0, 0, 0)) +
                     chunk(b"IDAT", zlib.compress(b"".join(b"\0" + row for row in rows), 9)) + chunk(b"IEND", b""))


def sheet(pages, columns):
    """Several pages of one size side by side on grey."""
    grey, gap = b"\x80", 8
    width, height = pages[0][0], len(pages[0][1])
    rows = []
    for at in range(0, len(pages), columns):
        line = pages[at:at + columns]
        for y in range(height):
            row = (grey * 3 * gap).join(page[1][y] for page in line)
            rows.append(row + grey * (3 * (columns * (width + gap) - gap) - len(row)))
        rows += [grey * len(rows[0])] * gap
    return columns * (width + gap) - gap, rows[:-gap]


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        app_host.run(main, tmp, *sys.argv[2:3])
        pages = {raw.stem: picture(raw.read_bytes()) for raw in sorted(Path(tmp).glob("*.raw"))}
    for name, page in pages.items():
        png(page, folder / (name + ".png"))
    for way, columns in (("upright", 6), ("side", 4)):
        for part, names in sheets.items():
            png(sheet([pages[n + "-" + way] for n in names], columns), folder / ("sheet-" + part + "-" + way + ".png"))
    print("drawn:", len(pages), "pages in", folder)

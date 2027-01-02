#pragma once

#include "profiles.h"
#include "skinwalker_themes.h"
#include "skateboard/navbar.h"
#include <algorithm>
#include <cstdio>

class ProfilePads final : public skateboard::Screen {
public:
    // A pad is wide enough for eleven characters at full size, the longest word on any of them,
    // and high enough for four lines, or three above an OPEN strip.
    static constexpr int padHeight = 96, textScale = 2, line = 9 * textScale, letters = 11;
    static constexpr int lowest = 84;                    // Four lines and their edges still fit in this.
    // The OPEN strip under a family: a third of the pad, and never lower than a finger needs.
    static constexpr int stripHigh(int pad) { return pad / 3 < 30 ? 30 : pad / 3; }
    struct Layout {
        skateboard::Rect viewport;
        int columns, width, gap, limit, slots;
        int high = padHeight;
        skateboard::Rect pad(std::size_t index, int offset) const {
            const auto slot = static_cast<int>(index);
            return {viewport.x + (slot % columns) * (width + gap),
                    viewport.y + (slot / columns) * (high + gap) - offset, width, high};
        }
    };

    // The adult toy pads (11 signals, and KIIROO NAMES holding three), shown under HACKER only while ADULT TOYS is on.
    static constexpr bool adultToy(unsigned id) { return id >= 263 && id <= 276; }
    enum CategoryId { Trackers, Hacker, Cameras, Field, Fleet };
    struct CatalogEntry { const char* label; const char* requirement; CategoryId category; };
    inline static constexpr CatalogEntry external[] = {
        {"PINEAPPLE", "XIAO WI-FI", Hacker},
        {"WI-FI TRAFFIC", "XIAO BENCH", Fleet},
        {"ZIGBEE", "PLANNED", Field},
        {"THREAD", "PLANNED", Field},
        {"MATTER", "PLANNED", Field},
    };
    struct Category {
        const char* label;
        skateboard::Glyph glyph;
        std::array<unsigned, 44> ids;
    };
    inline static constexpr Category categories[] = {
        {"TRACKERS", skateboard::Glyph::Fix, {2, 3, 6, 24, 285, 279, 288}},
        {"HACKER", skateboard::Glyph::Nodes, {1, 309, 319, 320, 20, 277, 263, 264, 265, 266, 267, 268, 269, 270, 271, 272, 273, 274}},
        {"CAMERAS", skateboard::Glyph::Ring, {9, 23, 16, 281, 284, 313, 308, 291, 31, 29, 303, 307, 40, 43, 116, 45, 46, 96, 58, 89, 71, 54, 101, 59, 60, 134, 85, 130, 64, 44, 55, 258, 145, 153, 177, 200, 244, 321, 322, 342, 366, 333}},
        {"FIELD", skateboard::Glyph::Scan, {34, 28, 302, 299, 19, 39, 95, 75, 76, 57, 66, 113, 91, 131, 72, 56, 68, 49, 82, 63, 81, 103, 52, 73, 74, 123, 109, 222, 325}},
        {"FLEET", skateboard::Glyph::Flag, {42, 53, 48, 86, 70, 51, 115, 84, 87, 67, 94, 128, 78, 77, 117, 92, 88, 233, 330, 326, 337, 341}},
    };
    void (*sampleTouch)() = nullptr;
    bool individual = false;
    bool vendorRadio = false;
    bool toys = false;  // ADULT TOYS setting; off by default.
    // A family opened from its OPEN strip: the first profile id of that family, 0 when none.
    // Its signals are then listed one to a pad, and each runs on its own. The header's back arrow
    // closes it, where it was opened.
    unsigned opened = 0;
    int openedFrom = 0;
    void open(unsigned id) { openedFrom = offset; opened = id; populate(); }
    void close(skateboard::Size size) {
        opened = 0;
        populate();
        offset = std::min(openedFrom, layout(size).limit);
    }
    bool single() const { return individual || opened; }
    // A family pad with more than one signal can be opened, in the families grid only.
    const ProfileFamily* openable(unsigned index) const {
        if (single() || index >= profileCount) return nullptr;
        const auto* family = familyFor(index);
        return family && family->count > 1 ? family : nullptr;
    }
    bool slow = false;  // Slow timing selected: a Wi-Fi family pad shows its own, longer total.
    unsigned duration = 180;
    unsigned entries[profileCount + sizeof external / sizeof external[0]]{};
    unsigned count = 0;
    void populate() {
        count = 0;
        offset = 0;
        if (const auto* family = opened ? familyFor(opened - 1) : nullptr) {
            for (unsigned i = 0; i < family->count; ++i) entries[count++] = family->ids[i];
            return;
        }
        opened = 0;
        for (unsigned id : categories[category].ids) {
            if (!id) break;
            if (adultToy(id) && !toys) continue;
            if (vendorRadio && id == 258) id = 135;  // Action camera Wi-Fi
            if (vendorRadio && id == 9) id = 47;  // Axon Wi-Fi
            if (vendorRadio && id == 16) id = 61;  // Flock Wi-Fi
            const auto* family = id <= profileCount ? familyFor(id - 1) : nullptr;
            if (individual && family) {
                for (unsigned i = 0; i < family->count; ++i) entries[count++] = family->ids[i];
            } else entries[count++] = id;
        }
        for (unsigned i = 0; i < sizeof external / sizeof external[0]; ++i)
            if (external[i].category == category) entries[count++] = profileCount + i + 1;
        offset = 0;
    }
    static constexpr unsigned categoryCount = sizeof categories / sizeof categories[0];
    unsigned category = 0;
    Layout layout(skateboard::Size size) const {
        const auto chrome = skateboard::chrome(size);
        const int columns = size.width > size.height ? 3 : 2;
        // Match the list gutter: six pixels of clearance and a six-pixel rail.
        const int width = size.width - 2 * chrome.gap - 12;
        const int across = (width - (columns - 1) * chrome.gap) / columns;
        const int rows = (count + columns - 1) / columns;
        const int inset = chrome.gap / 2;
        const skateboard::Rect viewport{chrome.gap, chrome.header.h + inset, width,
                                         size.height - chrome.header.h - 2 * inset};
        // A row that would lose only its bottom edge is given all of itself: the rows are made a little lower so
        // it fits whole. Seen with the run's status line up, which cut the second row through its OPEN strip.
        // Less of a row than that is left cut, to say there is more below.
        int high = padHeight;
        const int whole = (viewport.h + chrome.gap) / (padHeight + chrome.gap);
        const int shown = viewport.h - whole * (padHeight + chrome.gap);
        if (rows > whole && shown * 10 >= padHeight * 7) {
            const int lower = (viewport.h - whole * chrome.gap) / (whole + 1);
            if (lower >= lowest) high = lower;
        }
        return {viewport, columns, across, chrome.gap,
                std::max(0, rows * (high + chrome.gap) - chrome.gap - viewport.h), static_cast<int>(count), high};
    }

    // Actions: first + profile index starts a pad; first + profileCount + category picks a tab;
    // open + profile index opens that pad's family.
    ProfilePads(skateboard::Action first, skateboard::Action stop)
        : first_(first), stop_(stop), open_(first + profileCount + categoryCount) { populate(); }

    int offset = 0;
    std::size_t selected = 0, variant = profileCount;
    bool canStart = false, canStop = false;

    void keepVisible(skateboard::Size size) {
        const auto grid = layout(size);
        const auto item = std::find(entries, entries + count, profiles[selected].id);
        if (item == entries + count) return;
        const auto pad = grid.pad(item - entries, offset);
        const int below = pad.y + pad.h - (grid.viewport.y + grid.viewport.h);
        offset = std::clamp(offset + (pad.y < grid.viewport.y ? pad.y - grid.viewport.y : std::max(0, below)),
                            0, grid.limit);
    }

    void paint(skateboard::Painter& painter, skateboard::Size size, const skateboard::Theme& theme) const override {
        using namespace skateboard;
        painter.fill({0, 0, size.width, size.height}, theme.background);
        const auto grid = layout(size);
        ClippedPainter ink(painter, grid.viewport);
        for (std::size_t i = 0; i < static_cast<std::size_t>(grid.slots); ++i) {
            const unsigned index = entries[i] - 1;
            const Rect pad = grid.pad(i, offset);
            if (!intersect(pad, grid.viewport).h) continue;
            if (sampleTouch) sampleTouch();
            const bool running = canStop && selected == index;
            const uint16_t label = running ? theme.onAccent : canStart ? theme.bright : theme.disabled;
            ink.fill(pad, running ? theme.accent : theme.panel);
            ink.outline(pad, running ? theme.accentHigh : theme.border);
            const bool local = index < profileCount;
            const char* group = local && !single() ? groupLabel(index) : nullptr;
            const ProfileFamily* family = running ? nullptr : openable(index);
            const int strip = family ? stripHigh(pad.h) : 0;
            const char* name = !local ? external[index-profileCount].label : group ? group : profiles[index].label;
            char localDetail[24]{};
            const char* detail = nullptr;
            const bool wifi = !running && (index == 8 || index == 15 || index == 27);
            if (!running) {
                if (local) {
                    const unsigned variants = slow && !single() ? slowVariants(index) : 0;
                    if (variants) snprintf(localDetail, sizeof localDetail, "WI-FI %u:%02u", variants / 2, variants % 2 * 30);
                    else snprintf(localDetail, sizeof localDetail, "%s %u:%02u", profiles[index].wifiAddress ? "WI-FI" : "BLE", duration / 60, duration % 60);
                    detail = localDetail;
                } else detail = external[index-profileCount].requirement;
            }
            // A name is broken between its words, or after a hyphen.
            const int width = pad.w - 6;
            char titles[4][letters + 1]{};
            unsigned rows = 0;
            while (*name && rows < 4) {
                const int left = std::strlen(name);
                int length = std::min<int>(left, letters);
                if (length < left && name[length] != ' ') {
                    while (length > 0 && name[length] != ' ' && !(length > 3 && name[length - 1] == '-')) --length;
                    if (!length) length = letters;   // No word is this long: app_test.py holds every name to it.
                }
                std::memcpy(titles[rows++], name, length);
                name += length;
                while (*name == ' ') ++name;
            }
            // The last word of the signal's own label; a label of one word has nothing to add.
            const char* signature = running && group && variant < profileCount
                ? std::strrchr(profiles[variant].label, ' ') : nullptr;
            if (signature) ++signature;
            const int height = line * (rows + bool(signature) + bool(detail) + wifi + running);
            int top = pad.y + (pad.h - strip - height) / 2;
            const auto write = [&](const char* text, uint16_t colour) {
                ink.text({pad.x + 3, top, width, line}, text, colour, textScale);
                top += line;
            };
            for (unsigned row = 0; row < rows; ++row) write(titles[row], label);
            const uint16_t note = running ? theme.onAccent : theme.muted;
            if (signature) write(signature, note);
            if (detail) write(detail, note);
            if (wifi) write("WI-FI XIAO", note);
            if (running) write("STOP", label);
            if (family) {
                const Rect open{pad.x, pad.y + pad.h - strip, pad.w, strip};
                ink.fill({open.x + 1, open.y, open.w - 2, 1}, theme.border);
                char text[16];
                snprintf(text, sizeof text, "OPEN %u", family->count);
                ink.text({open.x + 3, open.y + (open.h - line) / 2, open.w - 6, line}, text,
                         canStart ? theme.accent : theme.disabled, textScale);
            }
        }
        if (grid.limit) {
            const Rect rail{grid.viewport.x + grid.viewport.w + 6, grid.viewport.y,
                            6, grid.viewport.h};
            const int height = rail.h * rail.h / (rail.h + grid.limit);
            painter.fill(rail, theme.border);
            painter.fill({rail.x, rail.y + (rail.h - height) * offset / grid.limit, rail.w, height}, theme.accent);
        }
    }

    skateboard::HitList hits(skateboard::Size size) const override {
        skateboard::HitList hits;
        const auto grid = layout(size);
        for (int i = 0; i < grid.slots; ++i) {
            const unsigned index = entries[i] - 1;
            const bool running = canStop && selected == index;
            const auto pad = grid.pad(i, offset);
            const auto rect = skateboard::intersect(pad, grid.viewport);
            if (!rect.h || !rect.w) continue;
            if (index >= profileCount) continue;
            if (!running && openable(index)) {
                const int strip = stripHigh(pad.h);
                const skateboard::Rect run{pad.x, pad.y, pad.w, pad.h - strip};
                const skateboard::Rect open{pad.x, pad.y + pad.h - strip, pad.w, strip};
                const auto runHit = skateboard::intersect(run, grid.viewport);
                const auto openHit = skateboard::intersect(open, grid.viewport);
                if (runHit.h) hits.add(runHit, first_ + static_cast<skateboard::Action>(index), canStart, profiles[index].id);
                if (openHit.h) hits.add(openHit, open_ + static_cast<skateboard::Action>(index), canStart, profiles[index].id);
                continue;
            }
            hits.add(rect,
                     running ? stop_ : first_ + static_cast<skateboard::Action>(index),
                     running || canStart, profiles[index].id);
        }
        return hits;
    }

private:
    const skateboard::Action first_, stop_, open_;
public:
    skateboard::Action openAction(std::size_t index) const { return open_ + static_cast<skateboard::Action>(index); }
};

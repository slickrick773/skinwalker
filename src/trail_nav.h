#pragma once
#include "trail_art.h"
#include <algorithm>
#include <cstring>

namespace trailArt {
// A mark is a 16-level mask: 0 leaves the paper alone, 15 is full ink.
inline int level(const Mark& mark, int x, int y) {
    x = std::clamp(x, 0, mark.w - 1);
    y = std::clamp(y, 0, mark.h - 1);
    const int pixel = y * mark.w + x;
    return (mark.pixels[pixel / 2] >> (pixel % 2 ? 0 : 4)) & 15;
}
// Paper to ink in 256 steps.
inline uint16_t shade(uint16_t paper, uint16_t ink, int value) {
    auto mix = [value](int from, int to) { return from + (to - from) * value / 255; };
    return uint16_t(mix(paper >> 11, ink >> 11) << 11 | mix((paper >> 5) & 63, (ink >> 5) & 63) << 5 |
                    mix(paper & 31, ink & 31));
}
// The mark at width x height, centred in the box. Between the mask's own pixels the
// level is interpolated, so a mark drawn larger than it was sampled stays smooth.
inline void drawSized(skateboard::Painter& painter, skateboard::Rect box, const Mark& mark,
                      int width, int height, uint16_t paper, uint16_t ink) {
    if (width <= 0 || height <= 0) return;
    const int left = box.x + (box.w - width) / 2, top = box.y + (box.h - height) / 2;
    for (int y = 0; y < height; ++y) {
        const int sy = std::max(0, (2 * y + 1) * mark.h * 128 / height - 128), y0 = sy >> 8, fy = sy & 255;
        for (int x = 0; x < width; ++x) {
            const int sx = std::max(0, (2 * x + 1) * mark.w * 128 / width - 128), x0 = sx >> 8, fx = sx & 255;
            const int upper = level(mark, x0, y0) * (256 - fx) + level(mark, x0 + 1, y0) * fx;
            const int lower = level(mark, x0, y0 + 1) * (256 - fx) + level(mark, x0 + 1, y0 + 1) * fx;
            const int value = (upper * (256 - fy) + lower * fy) * 17 >> 16;   // 0..255
            if (value) painter.fill({left + x, top + y, 1, 1}, shade(paper, ink, value));
        }
    }
}
// The mark at its own size, or narrower where the box is.
inline void draw(skateboard::Painter& painter, skateboard::Rect box, const Mark& mark,
                 uint16_t paper, uint16_t ink) {
    const int width = std::min(box.w, mark.w);
    if (width <= 0) return;
    drawSized(painter, box, mark, width, std::min(box.h, mark.h * width / mark.w), paper, ink);
}

// The place you are in is the one drawn in the accent colour. No underline: its
// rows go to the marks, drawn as tall as the bar allows above the labels.
inline void footer(skateboard::Painter& painter, skateboard::Size size,
                   const skateboard::NavBarModel& nav, const skateboard::Theme& theme) {
    using namespace skateboard;
    const auto bar = navBarBounds(size);
    painter.fill(bar, theme.background);
    painter.fill({0, bar.y, bar.w, 1}, theme.border);
    constexpr int labelRows = 11;   // one line of the small text and its margin
    for (unsigned i = 0; i < nav.count; ++i) {
        const Rect r = navBarItemBounds(size, nav.count, i);
        const bool chosen = i == nav.selected;
        const Rect art{r.x + 2, r.y + 3, r.w - 4, r.h - 5 - labelRows};
        const Mark& mark = tabs[i];
        int height = art.h, width = mark.w * height / mark.h;
        if (width > art.w) { width = art.w; height = mark.h * width / mark.w; }
        drawSized(painter, art, mark, width, height, theme.background, chosen ? theme.accent : theme.bright);
        painter.label({r.x + 1, r.y + r.h - labelRows - 1, r.w - 2, labelRows - 1}, nav.items[i].label,
                      chosen ? theme.accent : theme.text, Align::Center, 1);
    }
}
}

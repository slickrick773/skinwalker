// Part of main.cpp's single translation unit: included once from there, in order, after
// the includes and globals it uses. Moved out of main.cpp unchanged.
// The settings saved on the board.
#pragma once

struct DisplaySettings {
    uint8_t theme = signalTrailIndex, brightness = 80, textSize = 0, rotation = 1, dim = 2;

    uint8_t volume = 50, keyClick = 0, mode = 0, individual = 0, vendorRadio = 0, toys = 0;
    uint8_t crew = 0;          // The crew's themes that a code has opened, a bit each (skinwalker_themes.h).
    uint8_t crewMore = 0;      // Those after the first eight.
    constexpr uint16_t opened() const { return static_cast<uint16_t>(crew | crewMore << 8); }

    bool valid() const {
        return theme < skinwalkerThemes.size() && brightness >= 10 && brightness <= 100 &&
               textSize <= 2 && rotation <= 1 && dim <= 3 && volume <= 100 && keyClick <= 1 && mode < timingCount && individual <= 1 && vendorRadio <= 1 && toys <= 1;
    }
};

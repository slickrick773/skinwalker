#pragma once

#include "veil.h"
#include "skateboard/theme_registry.h"
#include <array>
#include <cstdint>

// Lookout's themes, in its order, so the two handhelds look like one family and a place in the list
// means the same on both. Each value is a role in Theme's order: background, panel, border, text;
// accent, muted, bright, accentHigh; success, warning, danger; onAccent, disabled, unavailable. They
// are copied from Lookout's src/lookout_themes.h, and tests/themes_match_test.cpp fails when the two
// differ at the pinned Lookout. Our own colours, nobody's logo.
namespace palette {
// Lookout's own ten palettes (nine open to everyone, one behind a crew code), each value a role in Theme's order: background, panel, border, text;
// accent, muted, bright, accentHigh; success, warning, danger; onAccent, disabled, unavailable.
// In every one but Slime a HIGH alert is red and a MED one yellow or orange, and nothing else is.
// The boot art's black, bone and cyan. What a new board starts with.
inline constexpr skateboard::Theme nightOwl{
    skateboard::rgb565(0x000000),skateboard::rgb565(0x10161A),skateboard::rgb565(0x4A5A64),skateboard::rgb565(0xE9DDD3),
    skateboard::rgb565(0x00E5F2),skateboard::rgb565(0x9AA3A6),skateboard::rgb565(0xFFF7EE),skateboard::rgb565(0x7CF4FF),
    skateboard::rgb565(0x6FE0A8),skateboard::rgb565(0xF2C766),skateboard::rgb565(0xFF5252),
    skateboard::rgb565(0x000000),skateboard::rgb565(0x8E979B),skateboard::rgb565(0xF2C766)
};
// Black and one slime green, and nothing else: every
// line, word, icon and alert in the green, grey only for what cannot be tapped.
inline constexpr skateboard::Theme slime{
    skateboard::rgb565(0x000000),skateboard::rgb565(0x000000),skateboard::rgb565(0xB0FF1A),skateboard::rgb565(0xB0FF1A),
    skateboard::rgb565(0xB0FF1A),skateboard::rgb565(0xB0FF1A),skateboard::rgb565(0xB0FF1A),skateboard::rgb565(0xB0FF1A),
    skateboard::rgb565(0xB0FF1A),skateboard::rgb565(0xB0FF1A),skateboard::rgb565(0xB0FF1A),
    skateboard::rgb565(0x000000),skateboard::rgb565(0x6E6E6E),skateboard::rgb565(0x6E6E6E)
};
// Greys only, so the one colour on a page is an alert.
inline constexpr skateboard::Theme blackout{
    skateboard::rgb565(0x000000),skateboard::rgb565(0x101010),skateboard::rgb565(0x505050),skateboard::rgb565(0xD8D8D8),
    skateboard::rgb565(0xFFFFFF),skateboard::rgb565(0x989898),skateboard::rgb565(0xFFFFFF),skateboard::rgb565(0xFFFFFF),
    skateboard::rgb565(0xD8D8D8),skateboard::rgb565(0xFFB020),skateboard::rgb565(0xFF2020),
    skateboard::rgb565(0x000000),skateboard::rgb565(0x888888),skateboard::rgb565(0xFFB020)
};
// Red on black.
inline constexpr skateboard::Theme bloodMoon{
    skateboard::rgb565(0x000000),skateboard::rgb565(0x160205),skateboard::rgb565(0xA0182A),skateboard::rgb565(0xFFC2BA),
    skateboard::rgb565(0xFF2A36),skateboard::rgb565(0xC96F6A),skateboard::rgb565(0xFFFFFF),skateboard::rgb565(0xFF6A60),
    skateboard::rgb565(0xFF9A88),skateboard::rgb565(0xFFC400),skateboard::rgb565(0xFF2A36),
    skateboard::rgb565(0x000000),skateboard::rgb565(0x9A5350),skateboard::rgb565(0xFFC400)
};
// Hot pink and electric cyan on deep violet.
inline constexpr skateboard::Theme ultraviolet{
    skateboard::rgb565(0x0B0018),skateboard::rgb565(0x1C0636),skateboard::rgb565(0x7A2BD6),skateboard::rgb565(0xF0DDFF),
    skateboard::rgb565(0xFF2BD6),skateboard::rgb565(0xB58AE0),skateboard::rgb565(0xFFFFFF),skateboard::rgb565(0x22F0FF),
    skateboard::rgb565(0x22F0FF),skateboard::rgb565(0xFFE600),skateboard::rgb565(0xFF3358),
    skateboard::rgb565(0x0B0018),skateboard::rgb565(0x9A78C0),skateboard::rgb565(0xFFE600)
};
// Acid green on poison purple.
inline constexpr skateboard::Theme toxic{
    skateboard::rgb565(0x08000F),skateboard::rgb565(0x1A0530),skateboard::rgb565(0x6A1FA8),skateboard::rgb565(0xD8FFB0),
    skateboard::rgb565(0x7CFF00),skateboard::rgb565(0xA98CC4),skateboard::rgb565(0xFFFFFF),skateboard::rgb565(0x9DFF3C),
    skateboard::rgb565(0x7CFF00),skateboard::rgb565(0xFFD000),skateboard::rgb565(0xFF2E4D),
    skateboard::rgb565(0x08000F),skateboard::rgb565(0x9279AC),skateboard::rgb565(0xFFD000)
};
// Black and blood red, with toxic green for everything alive.
inline constexpr skateboard::Theme hellspawn{
    skateboard::rgb565(0x000000),skateboard::rgb565(0x14040A),skateboard::rgb565(0xA3122A),skateboard::rgb565(0xE6E6E6),
    skateboard::rgb565(0x39FF14),skateboard::rgb565(0xA88E94),skateboard::rgb565(0xFFFFFF),skateboard::rgb565(0x39FF14),
    skateboard::rgb565(0x39FF14),skateboard::rgb565(0xFFB020),skateboard::rgb565(0xFF2D2D),
    skateboard::rgb565(0x000000),skateboard::rgb565(0x8C7A80),skateboard::rgb565(0xFFB020)
};
// Black and cobalt with edges of ice. The panels are a real blue, not a tint of black.
inline constexpr skateboard::Theme subZero{
    skateboard::rgb565(0x000000),skateboard::rgb565(0x08225A),skateboard::rgb565(0x5CCBFF),skateboard::rgb565(0xE6F8FF),
    skateboard::rgb565(0x4FC3FF),skateboard::rgb565(0x9CC9F0),skateboard::rgb565(0xFFFFFF),skateboard::rgb565(0xB4F1FF),
    skateboard::rgb565(0x5CFFE0),skateboard::rgb565(0xFFC93C),skateboard::rgb565(0xFF4C5A),
    skateboard::rgb565(0x00060F),skateboard::rgb565(0x86A6D0),skateboard::rgb565(0xFFC93C)
};
// For Cosmic Muffin: deep space, nebula pink, the gold of the swirl and the teal of the rim.
inline constexpr skateboard::Theme crewSix{
    skateboard::rgb565(0x05031A),skateboard::rgb565(0x140F3C),skateboard::rgb565(0x2FA8B8),skateboard::rgb565(0xFFE3F4),
    skateboard::rgb565(0xFF6FD0),skateboard::rgb565(0xA79BE8),skateboard::rgb565(0xFFFFFF),skateboard::rgb565(0xFFB45C),
    skateboard::rgb565(0x5CF2E0),skateboard::rgb565(0xFFD447),skateboard::rgb565(0xFF3D5E),
    skateboard::rgb565(0x05031A),skateboard::rgb565(0x8E84C4),skateboard::rgb565(0xFFD447)
};
// Black on white, for sun.
inline constexpr skateboard::Theme daylight{
    skateboard::rgb565(0xFFFFFF),skateboard::rgb565(0xFFFFFF),skateboard::rgb565(0x000000),skateboard::rgb565(0x000000),
    skateboard::rgb565(0x0038D0),skateboard::rgb565(0x3A3A3A),skateboard::rgb565(0x000000),skateboard::rgb565(0x0038D0),
    skateboard::rgb565(0x006B2D),skateboard::rgb565(0x8A4A00),skateboard::rgb565(0xC80000),
    skateboard::rgb565(0xFFFFFF),skateboard::rgb565(0x5A5A5A),skateboard::rgb565(0x8A4A00)
};
// A graveyard at night, rotten green and a little brain.
inline constexpr skateboard::Theme crewOne{
    skateboard::rgb565(0x000000),skateboard::rgb565(0x101A0C),skateboard::rgb565(0x4F7A34),skateboard::rgb565(0xD6E8B8),
    skateboard::rgb565(0x8FD14A),skateboard::rgb565(0x95A886),skateboard::rgb565(0xFFFFFF),skateboard::rgb565(0xFF8FB8),
    skateboard::rgb565(0x8FD14A),skateboard::rgb565(0xFFC23C),skateboard::rgb565(0xFF3A3A),
    skateboard::rgb565(0x000000),skateboard::rgb565(0x829276),skateboard::rgb565(0xFFC23C)
};
// The northern lights over a black sky.
inline constexpr skateboard::Theme crewTwo{
    skateboard::rgb565(0x010814),skateboard::rgb565(0x08203A),skateboard::rgb565(0x2C7C8C),skateboard::rgb565(0xDDF6F0),
    skateboard::rgb565(0x3DFFB0),skateboard::rgb565(0x93B4C4),skateboard::rgb565(0xFFFFFF),skateboard::rgb565(0xC9A0FF),
    skateboard::rgb565(0x3DFFB0),skateboard::rgb565(0xFFD24A),skateboard::rgb565(0xFF4560),
    skateboard::rgb565(0x010814),skateboard::rgb565(0x7F9DB0),skateboard::rgb565(0xFFD24A)
};
// Black, slate and a line of hot pink.
inline constexpr skateboard::Theme crewThree{
    skateboard::rgb565(0x000000),skateboard::rgb565(0x24252B),skateboard::rgb565(0xB04C84),skateboard::rgb565(0xF6E4EC),
    skateboard::rgb565(0xF068B0),skateboard::rgb565(0xA4A0AA),skateboard::rgb565(0xFFFFFF),skateboard::rgb565(0xFF9FD0),
    skateboard::rgb565(0x7FE0A8),skateboard::rgb565(0xFFD24A),skateboard::rgb565(0xFF3048),
    skateboard::rgb565(0x000000),skateboard::rgb565(0x85828C),skateboard::rgb565(0xFFD24A)
};
// Black, bone and lilac.
inline constexpr skateboard::Theme crewFour{
    skateboard::rgb565(0x000000),skateboard::rgb565(0x17121E),skateboard::rgb565(0x6A4A8C),skateboard::rgb565(0xEFE6D6),
    skateboard::rgb565(0xC9A2FF),skateboard::rgb565(0xA59AAE),skateboard::rgb565(0xFFFFFF),skateboard::rgb565(0xF2E3BE),
    skateboard::rgb565(0xA8E6A0),skateboard::rgb565(0xFFC850),skateboard::rgb565(0xFF3850),
    skateboard::rgb565(0x000000),skateboard::rgb565(0x91869A),skateboard::rgb565(0xFFC850)
};
// Black, parchment and doubloon gold, with green and cyan. The same
// colours as Lookout's (2026-12-18). A MED alert is a deeper orange here, to stay
// apart from the gold.
inline constexpr skateboard::Theme crewFive{
    skateboard::rgb565(0x000000),skateboard::rgb565(0x12130C),skateboard::rgb565(0x5C5230),skateboard::rgb565(0xE6CD86),
    skateboard::rgb565(0x2FD6E8),skateboard::rgb565(0x9C936F),skateboard::rgb565(0xFFF1CF),skateboard::rgb565(0xFFD86B),
    skateboard::rgb565(0x3BE84A),skateboard::rgb565(0xFF7A1A),skateboard::rgb565(0xFF4A44),
    skateboard::rgb565(0x000000),skateboard::rgb565(0x7A7358),skateboard::rgb565(0xFF7A1A)
};
// White on black and nothing between.
inline constexpr skateboard::Theme crewSeven{
    skateboard::rgb565(0x000000),skateboard::rgb565(0x000000),skateboard::rgb565(0xFFFFFF),skateboard::rgb565(0xFFFFFF),
    skateboard::rgb565(0xFFFFFF),skateboard::rgb565(0xB4B4B4),skateboard::rgb565(0xFFFFFF),skateboard::rgb565(0xFFFFFF),
    skateboard::rgb565(0x5CFF8A),skateboard::rgb565(0xFFD24A),skateboard::rgb565(0xFF3A3A),
    skateboard::rgb565(0x000000),skateboard::rgb565(0x8A8A8A),skateboard::rgb565(0xFFD24A)
};
// The void, blood, bone and a violet flame.
inline constexpr skateboard::Theme crewEight{
    skateboard::rgb565(0x000000),skateboard::rgb565(0x000000),skateboard::rgb565(0xB00018),skateboard::rgb565(0xE8DCC4),
    skateboard::rgb565(0xD4001A),skateboard::rgb565(0x9A8F80),skateboard::rgb565(0xFFFFFF),skateboard::rgb565(0x9B30FF),
    skateboard::rgb565(0x7FD46A),skateboard::rgb565(0xFFC850),skateboard::rgb565(0xFF2A2A),
    skateboard::rgb565(0xF4ECD8),skateboard::rgb565(0x857A6C),skateboard::rgb565(0xFFC850)
};
// Black, charcoal and vermilion.
inline constexpr skateboard::Theme crewNine{
    skateboard::rgb565(0x000000),skateboard::rgb565(0x1C1D22),skateboard::rgb565(0xC8351F),skateboard::rgb565(0xF2EEE8),
    skateboard::rgb565(0xFF4A2E),skateboard::rgb565(0xA09A96),skateboard::rgb565(0xFFFFFF),skateboard::rgb565(0xFF4A2E),
    skateboard::rgb565(0x7FD46A),skateboard::rgb565(0xFFD24A),skateboard::rgb565(0xFF2A2A),
    skateboard::rgb565(0x000000),skateboard::rgb565(0x86807C),skateboard::rgb565(0xFFD24A)
};
}
// The first carries the trail: the drawn name on the landing page and the drawn footer. It is what
// a new board starts with. Lookout calls these colours Night owl; here they are SIGNAL TRAIL.
inline constexpr std::size_t signalTrailIndex = 0;
// Saved settings hold a place in this list: a new theme goes at the end.
inline constexpr std::array<skateboard::ThemeEntry, 18> skinwalkerThemes{{
    {"signal-trail","SIGNAL TRAIL",&palette::nightOwl},{"slime","SLIME",&palette::slime},{"blackout","BLACKOUT",&palette::blackout},
    {"blood-moon","BLOOD MOON",&palette::bloodMoon},{"ultraviolet","ULTRAVIOLET",&palette::ultraviolet},{"toxic","TOXIC",&palette::toxic},
    {"hellspawn","HELLSPAWN",&palette::hellspawn},{"sub-zero","SUB-ZERO",&palette::subZero},
    {"crew-6","CREW",&palette::crewSix},{"daylight","DAYLIGHT",&palette::daylight},
    {"crew-1","CREW",&palette::crewOne},{"crew-2","CREW",&palette::crewTwo},{"crew-3","CREW",&palette::crewThree},
    {"crew-4","CREW",&palette::crewFour},{"crew-5","CREW",&palette::crewFive},
    {"crew-7","CREW",&palette::crewSeven},{"crew-8","CREW",&palette::crewEight},{"crew-9","CREW",&palette::crewNine}
}};
// As in Lookout: nine of the first ten are everyone's, and the crew's nine open with a code typed on
// the number pad that six taps on the name bring up. Bit 0 of the saved crew setting opens the
// eleventh, and so on to the fifteenth; bit 5 opens the sixth, which keeps its place among the ten;
// the bits after it open those added later, into a second saved byte.
inline constexpr std::size_t openThemes = 10, crewSixAt = 8;
// Neither a code nor a crew name is in the image as text (veil.h, the same file as Lookout's): a code is held as
// the number made from it and a name scrambled, both worked out when the program is compiled.
inline constexpr std::size_t crewThemes = 9;
inline constexpr std::array<uint64_t, crewThemes> crewCodes{{
    0x147BC84EE7EB3E8Eull, 0xEFDA8A23CB2DF06Bull, 0x5809245F1B78187Dull, 0x4FCC3B0863CEC845ull, 0x1D80E24EED20F713ull,
    0x53AD7137EC8DAC6Eull, 0x3713DB4EFB7F3E23ull, 0x774F184FC73DA840ull, 0x5208674F0B0A0954ull
}};
inline constexpr uint64_t crewHide = veil::number("0000");
constexpr std::size_t crewTheme(std::size_t code) { return code < 5 ? openThemes + code : code == 5 ? crewSixAt : openThemes + code - 1; }
inline constexpr uint32_t crewKey = 0x5EC0DE17u;
inline constexpr std::array<veil::Hidden, crewThemes> crewNames{{
    veil::Hidden{{0xF9,0x34,0x42,0x56,0x50,0x0B,0x07,0xB8,0x85,0x89,0x5A,0xB0}},
    veil::Hidden{{0x6F,0xB9,0x9A,0xD3,0xA4,0xE8,0x70,0x94,0x86,0x9E,0x70,0xE7}},
    veil::Hidden{{0x8F,0xFF,0x70,0x33,0xCF,0xE6,0x6A,0x3F,0xC8,0xC5,0xC9,0xBB}},
    veil::Hidden{{0x11,0xEB,0x6B,0xD6,0xF9,0xC2,0x8A,0x36,0xA5,0x75,0x5E,0xAE}},
    veil::Hidden{{0x1F,0x8D,0xE4,0x6E,0xF5,0xDE,0x2A,0x09,0x2E,0xDC,0xB6,0x33}},
    veil::Hidden{{0x36,0xBE,0x8A,0xD4,0x5E,0xC4,0xDE,0xC2,0xBB,0x02,0x3B,0x6D}},
    veil::Hidden{{0xF4,0x9A,0x70,0xAE,0x38,0x38,0xAC,0x00,0xBB,0x1F,0x05,0xE7}},
    veil::Hidden{{0x5F,0xCD,0x5B,0x56,0x6E,0xEA,0x88,0x0E,0x8B,0x55,0x54,0x6A}},
    veil::Hidden{{0x97,0xF8,0xD2,0x12,0xFF,0x90,0xCA,0x57,0x66,0xD4,0xB1,0x9C}}
}};
inline const char* crewName(std::size_t code) {
    static char shown[crewThemes][veil::room];
    if (code >= crewThemes) return "";
    veil::show(crewNames[code], crewKey + static_cast<uint32_t>(code), shown[code]);
    return shown[code];
}
// What THEME shows: a crew theme's name made readable only to be drawn.
inline const char* themeLabel(std::size_t i) {
    for (std::size_t code = 0; code < crewThemes; ++code) if (crewTheme(code) == i) return crewName(code);
    return i < skinwalkerThemes.size() ? skinwalkerThemes[i].label : "";
}
constexpr bool themeOpen(std::size_t i, uint16_t crew) {
    if (i == crewSixAt) return crew >> 5 & 1;
    if (i < openThemes) return true;
    return i < skinwalkerThemes.size() && (crew >> (i < openThemes + 5 ? i - openThemes : i - openThemes + 1) & 1);
}
// The list before 2026-12-17 was the kit's seven and then SIGNAL TRAIL. A saved place in it goes to
// the nearest of these, as Lookout did with the same seven: slick, high contrast, light, amber,
// terminal, cool blue, neutral grayscale, signal trail.
constexpr uint8_t themeFromKitList(uint8_t old) {
    constexpr uint8_t now[] = {0, 2, 9, 0, 0, 7, 2, 0};
    return old < sizeof now ? now[old] : uint8_t(signalTrailIndex);
}

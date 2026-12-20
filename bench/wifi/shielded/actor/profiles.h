#pragma once

#include <array>
#include <cstddef>
#include <cstdint>
#include <cstring>

struct Profile {
    unsigned id;
    const char* label;
    const char* name;
    uint16_t service;
    uint16_t company = 0;
    uint16_t makerData = 0;
    const uint8_t* wifiAddress = nullptr;
};

inline constexpr uint8_t efJohnsonBenchAddress[] = {0x00,0x08,0xB8,0xB0,0x0A,0x01};
inline constexpr uint8_t utilityBenchA[] = {0x00,0x09,0xBC,0xB0,0x0A,0x02};
inline constexpr uint8_t utilityBenchB[] = {0x00,0x16,0xED,0xB0,0x0A,0x03};
inline constexpr uint8_t airLinkBenchAddress[] = {0x00,0x14,0x3E,0xB0,0x0A,0x04};
inline constexpr uint8_t seonBenchAddress[] = {0x00,0x1C,0x3C,0xB0,0x0A,0x05};
inline constexpr Profile profiles[] = {
    {1, "FLIPPER 3082",     "SYNTH FLIPPER",  0x3082},
    {2, "FIND MY",     "SYNTH FIND MY",  0, 0x004C, 0x1219},
    {3, "TILE FEED",   "SYNTH TILE A",   0xFEED},
    {4, "TILE FEEC",   "SYNTH TILE B",   0xFEEC},
    {5, "TILE FD84",   "SYNTH TILE C",   0xFD84},
    {6, "SMARTTAG",    "SYNTH SMARTTAG", 0xFD5A},
    {7, "BATTERY",     "SYNTH BATTERY",  0x180F},
    {8, "MAKER ONLY",  "SYNTH MAKER",    0, 0x004C},
    {9,  "AXON FC81",  "SYNTH AXON A", 0xFC81},
    {10, "AXON FE6B",  "SYNTH AXON B", 0xFE6B},
    {11, "AXON FE6C",  "SYNTH AXON C", 0xFE6C},
    {12, "AXON MAKER", "SYNTH AXON M", 0, 0x034D},
    {13, "AXON NAME",  "Axon Device SYNTH", 0},
    {14, "NAME CTRL",  "Axon DevicX SYNTH", 0},
    {15, "SVC CTRL",   "SYNTH SERVICE", 0xFC80},
    {16, "FLOCK BLE",  "Flock SYNTH", 0},
    {17, "FLOCK CTRL", "FlocX SYNTH", 0},
    {18, "FLIPPER NAME", "Flipper SYNTH", 0},
    {19, "MESHTASTIC", "Meshtastic SYNTH", 0},
    {20, "WARDRIVEESP", "WardriveESP SYNTH", 0},
    {21, "FLIPPER 3081", "SYNTH FLIPPER 3081", 0x3081},
    {22, "FLIPPER 3083", "SYNTH FLIPPER 3083", 0x3083},
    {23, "BODYWORN", "BodyWorn SYNTH", 0},
    {24, "TRACKER FCB2", "SYNTH TRACKER FCB2", 0xFCB2},
    {25, "TRACKER FE33", "SYNTH TRACKER FE33", 0xFE33},
    {26, "TRACKER FE65", "SYNTH TRACKER FE65", 0xFE65},
    {27, "TRACKER 08C3", "SYNTH TRACKER 08C3", 0, 0x08C3},
    {28, "DRONE FFFA", "SYNTH DRONE FFFA", 0xFFFA},
    {29, "GLASSES FD5F", "SYNTH GLASSES FD5F", 0xFD5F},
    {30, "GLASSES 0D53", "SYNTH GLASSES 0D53", 0, 0x0D53},
    {31, "GLASSES 03C2", "SYNTH GLASSES 03C2", 0, 0x03C2},
    {32, "GLASSES 060C", "SYNTH GLASSES 060C", 0, 0x060C},
    {33, "GLASSES FE45", "SYNTH GLASSES FE45", 0xFE45},
    {34, "SENSOR 3100", "SYNTH SENSOR 3100", 0x3100},
    {35, "SENSOR 3200", "SYNTH SENSOR 3200", 0x3200},
    {36, "SENSOR 3300", "SYNTH SENSOR 3300", 0x3300},
    {37, "SENSOR 3400", "SYNTH SENSOR 3400", 0x3400},
    {38, "SENSOR 3500", "SYNTH SENSOR 3500", 0x3500},
    {39, "EF JOHNSON", "SYNTH EF JOHNSON", 0, 0, 0, efJohnsonBenchAddress},
    {40, "UTILITY A", "SYNTH UTILITY A", 0, 0, 0, utilityBenchA},
    {41, "UTILITY B", "SYNTH UTILITY B", 0, 0, 0, utilityBenchB},
    {42, "AIRLINK", "SYNTH AIRLINK", 0, 0, 0, airLinkBenchAddress},
    {43, "SEON DESIGN", "SYNTH SEON DESIGN", 0, 0, 0, seonBenchAddress},
};
inline constexpr std::size_t profileCount = sizeof profiles / sizeof profiles[0];

struct ProfileFamily {
    const char* label;
    std::array<unsigned, 5> ids;
    unsigned count;
};
inline constexpr ProfileFamily families[] = {
    {"UTILITY INC", {40, 41}, 2},
    {"FLIPPER", {1, 18, 21, 22}, 4},
    {"TILE", {3, 4, 5}, 3},
    {"AXON", {9, 10, 11, 12, 13}, 5},
    {"TRACKER", {24, 25, 26, 27}, 4},
    {"GLASSES", {29, 30, 31, 32, 33}, 5},
    {"GUNSHOT SENSOR", {34, 35, 36, 37, 38}, 5},
};
inline const ProfileFamily* familyFor(std::size_t index) {
    for (const auto& family : families)
        if (family.ids[0] == profiles[index].id) return &family;
    return nullptr;
}
inline const char* groupLabel(std::size_t index) {
    const auto* family = familyFor(index);
    return family ? family->label : nullptr;
}
inline std::size_t transmissionProfile(std::size_t index, uint32_t elapsed) {
    const auto* family = familyFor(index);
    if (!family) return index;
    return family->ids[(elapsed % 15000) * family->count / 15000] - 1;
}

// Static random address, in NimBLE byte order. Each fixture gets its own
// identity so observations of one profile cannot age another profile's row.
inline std::array<uint8_t, 6> fixtureAddress(const Profile& profile) {
    return {static_cast<uint8_t>(profile.id + 1), 0x20, 0, 0, 0, 0xC2};
}

struct Advertisement {
    char bytes[31]{};
    std::size_t size = 0;
};

inline Advertisement advertisement(const Profile& profile) {
    Advertisement data;
    const auto append = [&](uint8_t byte) { data.bytes[data.size++] = static_cast<char>(byte); };
    const auto nameLength = std::strlen(profile.name);
    const int evidenceSize = profile.makerData ? 6 : (profile.company || profile.service ? 4 : 0);
    if (3 + 2 + nameLength + evidenceSize > sizeof data.bytes) return data;

    append(2); append(0x01); append(0x06);
    append(static_cast<uint8_t>(nameLength + 1)); append(0x09);
    for (const char* c = profile.name; *c; ++c) append(static_cast<uint8_t>(*c));

    if (profile.company) {
        // The company ID is little-endian. Lookout reads the marker in
        // wire order (0x12, 0x19). This fixture ends immediately after it.
        append(profile.makerData ? 5 : 3); append(0xFF);
        append(profile.company & 0xFF); append(profile.company >> 8);
        if (profile.makerData) {
            append(profile.makerData >> 8); append(profile.makerData & 0xFF);
        }
    } else if (profile.service) {
        append(3); append(0x03);
        append(profile.service & 0xFF); append(profile.service >> 8);
    }
    return data;
}

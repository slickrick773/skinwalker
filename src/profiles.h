#pragma once

#include <array>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <initializer_list>

// Three signals Lookout tells from the air itself, not from a maker's list (Lookout src/air_alerts.h): a
// Pwnagotchi's beacon, a flood of frames that throw clients off a network, and an open network wearing a
// locked one's name. Each is a raw 802.11 frame or two, sent as the probe pads are, so the bytes are ours.
enum class RawKind : uint8_t { None, Pwnagotchi, EvilTwin };
struct Profile {
    unsigned id;
    const char* label;
    const char* name;
    uint16_t service;
    uint16_t company = 0;
    uint16_t makerData = 0;
    const uint8_t* wifiAddress = nullptr;
    const uint8_t* raw = nullptr;   // A whole BLE advertisement of 31 bytes, in place of one built from the fields above.
    unsigned asks = 0;              // Wi-Fi: not a network but a device asking for any. 1 as Flock's cameras do, 2 half like them.
    RawKind rawKind = RawKind::None;  // Wi-Fi: a raw frame or two from air_raw(), in place of a network or a request.
};

inline constexpr uint8_t efJohnsonBenchAddress[] = {0x00,0x08,0xB8,0xB0,0x0A,0x01};
inline constexpr uint8_t utilityBenchA[] = {0x00,0x09,0xBC,0xB0,0x0A,0x02};
inline constexpr uint8_t utilityBenchB[] = {0x00,0x16,0xED,0xB0,0x0A,0x03};
inline constexpr uint8_t airLinkBenchAddress[] = {0x00,0x14,0x3E,0xB0,0x0A,0x04};
inline constexpr uint8_t seonBenchAddress[] = {0x00,0x1C,0x3C,0xB0,0x0A,0x05};
// Asking for a network: a block of Liteon's, whose modules Flock's cameras have, and the rest made up.
inline constexpr uint8_t flockAsksWhole[] = {0x14,0x5A,0xFC,0x00,0x0B,0x01};
inline constexpr uint8_t flockAsksHalf[] = {0x14,0x5A,0xFC,0x00,0x0B,0x02};
// The three from-the-air pads. The handheld's own address while it plays each (made up, locally administered);
// the frames it sends carry their own addresses below.
inline constexpr uint8_t broadcast[6] = {0xFF,0xFF,0xFF,0xFF,0xFF,0xFF};
inline constexpr uint8_t pwnagotchiSta[] = {0x02,0x5A,0x4E,0x00,0x0C,0x01};
inline constexpr uint8_t twinSta[] = {0x02,0x5A,0x4E,0x00,0x0C,0x03};
// Pwngrid signs every Pwnagotchi beacon with this one sender; that is how Lookout knows one. The rest are ours.
inline constexpr uint8_t pwnagotchiSigner[] = {0xDE,0xAD,0xBE,0xEF,0xDE,0xAD};
inline constexpr uint8_t twinOpenBssid[] = {0x02,0x77,0x11,0x00,0x0C,0x01};
// Another maker's first three bytes than the open one's: Lookout from 0.9 takes a pair by one maker for one shop's own two networks.
inline constexpr uint8_t twinLockBssid[] = {0x02,0x5C,0x83,0x00,0x0C,0x02};
inline constexpr char twinName[] = "SKINWALKER-TWIN";
// A drone's own broadcast, Remote ID over Bluetooth: one message each, all from one address. The drone, its
// number and its pilot do not exist, and both places are in the open sea where the equator meets Greenwich's
// meridian. The layout is ASTM F3411's, public; the bytes are ours.
inline constexpr uint8_t droneBasic[31] = {30,0x16,0xFA,0xFF,0x0D,1, 0x02,0x12,
    'S','K','I','N','W','A','L','K','E','R','T','E','S','T','0','0','0','0','0','1', 0,0,0};
inline constexpr uint8_t dronePlace[31] = {30,0x16,0xFA,0xFF,0x0D,2, 0x12,0x20, 90, 20, 0,      // In the air, east, 5 m/s.
    0x10,0x27,0,0, 0x10,0x27,0,0, 0,0, 0x34,0x08, 0x34,0x08, 0,0, 0,0, 0,0};                    // 0.001 N 0.001 E, 50 m up.
inline constexpr uint8_t dronePilot[31] = {30,0x16,0xFA,0xFF,0x0D,3, 0x42,0x01,
    0x20,0x4E,0,0, 0x10,0x27,0,0, 1,0, 0, 0,0, 0,0, 0, 0,0, 0,0,0,0, 0};                         // 0.002 N 0.001 E, where the pilot is now.
inline constexpr uint8_t droneOperator[31] = {30,0x16,0xFA,0xFF,0x0D,4, 0x52,0x00,
    'N','O',' ','S','U','C','H',' ','P','I','L','O','T',0,0,0,0,0,0,0, 0,0,0};
// Wi-Fi name fixtures: a locally administered address, so only the network name can match.
inline constexpr uint8_t nameCases[][6] = {
    {0x02, 0x5A, 0x4E, 0x00, 0x0B, 0x00},
    {0x02, 0x5A, 0x4E, 0x00, 0x0B, 0x01},
    {0x02, 0x5A, 0x4E, 0x00, 0x0B, 0x02},
    {0x02, 0x5A, 0x4E, 0x00, 0x0B, 0x03},
    {0x02, 0x5A, 0x4E, 0x00, 0x0B, 0x04},
    {0x02, 0x5A, 0x4E, 0x00, 0x0B, 0x05},
    {0x02, 0x5A, 0x4E, 0x00, 0x0B, 0x06},
    {0x02, 0x5A, 0x4E, 0x00, 0x0B, 0x07},
    {0x02, 0x5A, 0x4E, 0x00, 0x0B, 0x08},
    {0x02, 0x5A, 0x4E, 0x00, 0x0B, 0x09},
    {0x02, 0x5A, 0x4E, 0x00, 0x0B, 0x0A},
    {0x02, 0x5A, 0x4E, 0x00, 0x0B, 0x0B},
    {0x02, 0x5A, 0x4E, 0x00, 0x0B, 0x0C},
    {0x02, 0x5A, 0x4E, 0x00, 0x0B, 0x0D},
    {0x02, 0x5A, 0x4E, 0x00, 0x0B, 0x0E},
    {0x02, 0x5A, 0x4E, 0x00, 0x0B, 0x0F},
};
struct VendorCase {
    uint8_t address[6];
    const char* vendor;
    bool alert;
};
// Fixed fixtures from the independently witnessed shielded inventory.
inline constexpr VendorCase vendorCases[] = {
    {{0x00, 0x1D, 0x96, 0x00, 0x0B, 0x00}, "WATCHGUARD VID", true},
    {{0x00, 0x23, 0xBD, 0x00, 0x0B, 0x01}, "DIGITAL ALLY", true},
    {{0x00, 0x24, 0x39, 0x00, 0x0B, 0x02}, "DIGITAL BARR", true},
    {{0x00, 0x25, 0xDF, 0x00, 0x0B, 0x03}, "AXON", true},
    {{0x00, 0x30, 0x44, 0x00, 0x0B, 0x04}, "CRADLEPOINT", false},
    {{0x00, 0x30, 0x7E, 0x00, 0x0B, 0x05}, "REDFLEX", true},
    {{0x00, 0xE0, 0x1C, 0x00, 0x0B, 0x06}, "CRADLEPOINT", false},
    {{0x08, 0x3C, 0x03, 0x00, 0x0B, 0x07}, "FEDERAL SIGNAL", true},
    {{0x1C, 0x82, 0x59, 0xD0, 0x0B, 0x08}, "STALKER RADAR", true},
    {{0x28, 0xEA, 0x5B, 0x00, 0x0B, 0x09}, "SAMSARA", true},
    {{0x38, 0x73, 0xEA, 0x00, 0x0B, 0x0A}, "L3 MOBILEVIS", true},
    {{0x48, 0x46, 0x8D, 0x00, 0x0B, 0x0B}, "ZEPCAM", true},
    {{0x58, 0xE8, 0x76, 0xC0, 0x0B, 0x0C}, "KUSTOM SIGNALS", true},
    {{0x6C, 0x18, 0x11, 0x00, 0x0B, 0x0D}, "DECATUR ELEC", true},
    {{0x70, 0xB3, 0xD5, 0x1C, 0x5B, 0x0E}, "ELSAG", true},
    {{0x70, 0xB3, 0xD5, 0x88, 0xAB, 0x0F}, "PERCEPTICS", true},
    {{0x9C, 0x83, 0xBF, 0x00, 0x0B, 0x10}, "PRO-VISION", true},
    {{0xB4, 0x1E, 0x52, 0x00, 0x0B, 0x11}, "FLOCK SAFETY", true},
    {{0xC0, 0xD3, 0x91, 0xE0, 0x0B, 0x12}, "SAMSARA", true},
    {{0xD4, 0x11, 0xD6, 0x00, 0x0B, 0x13}, "SHOTSPOTTER", true},
    {{0xFC, 0x01, 0x9E, 0x00, 0x0B, 0x14}, "VIEVU", true},
    {{0xFC, 0xDB, 0x21, 0x00, 0x0B, 0x15}, "SAMSARA", true},
    {{0x00, 0x00, 0xC3, 0x00, 0x0B, 0x16}, "HARRIS", false},
    {{0x00, 0x04, 0x4C, 0x00, 0x0B, 0x17}, "JENOPTIK", false},
    {{0x00, 0x04, 0x7D, 0x00, 0x0B, 0x18}, "MOTOROLA SOL", false},
    {{0x00, 0x06, 0xEC, 0x00, 0x0B, 0x19}, "HARRIS", false},
    {{0x00, 0x0A, 0x3E, 0x00, 0x0B, 0x1A}, "EADS TELECOM", false},
    {{0x00, 0x0A, 0xB1, 0x00, 0x0B, 0x1B}, "GENETEC", false},
    {{0x00, 0x0D, 0x4F, 0x00, 0x0B, 0x1C}, "KENWOOD", false},
    {{0x00, 0x0D, 0xCA, 0x00, 0x0B, 0x1D}, "TAIT", false},
    {{0x00, 0x0E, 0x06, 0x00, 0x0B, 0x1E}, "TEAM SIMOCO", false},
    {{0x00, 0x12, 0xE0, 0x00, 0x0B, 0x1F}, "CODAN", false},
    {{0x00, 0x14, 0x91, 0x00, 0x0B, 0x20}, "CODAN RADIO", false},
    {{0x00, 0x17, 0x28, 0x00, 0x0B, 0x21}, "SELEX COMMS", false},
    {{0x00, 0x17, 0x3D, 0x00, 0x0B, 0x22}, "NEOLOGY", false},
    {{0x00, 0x17, 0xF3, 0x00, 0x0B, 0x23}, "HARRIS", false},
    {{0x00, 0x18, 0x85, 0x00, 0x0B, 0x24}, "MOTOROLA SOL", false},
    {{0x00, 0x1A, 0x08, 0x00, 0x0B, 0x25}, "SIMOCO", false},
    {{0x00, 0x1E, 0x96, 0x00, 0x0B, 0x26}, "SEPURA", false},
    {{0x00, 0x1F, 0x92, 0x00, 0x0B, 0x27}, "MOTOROLA SOL", false},
    {{0x00, 0x1F, 0x9C, 0x00, 0x0B, 0x28}, "HAVIS", false},
    {{0x00, 0x22, 0xAF, 0x00, 0x0B, 0x29}, "SAFETY VISION", false},
    {{0x00, 0x23, 0xB9, 0x00, 0x0B, 0x2A}, "AIRBUS D&S", false},
    {{0x00, 0x24, 0xE6, 0x00, 0x0B, 0x2B}, "IN MOTION TECH", false},
    {{0x00, 0x26, 0xB3, 0x00, 0x0B, 0x2C}, "THALES", false},
    {{0x00, 0x40, 0xDE, 0x00, 0x0B, 0x2D}, "ELSAG DATAMAT", false},
    {{0x00, 0x50, 0xC2, 0xBE, 0x7B, 0x2E}, "GENETEC", false},
    {{0x00, 0x90, 0xC7, 0x00, 0x0B, 0x2F}, "ICOM", false},
    {{0x00, 0xA0, 0xD5, 0x00, 0x0B, 0x30}, "SIERRA WIRELES", false},
    {{0x00, 0xBF, 0x15, 0x00, 0x0B, 0x31}, "GENETEC", false},
    {{0x00, 0xE0, 0x6A, 0x00, 0x0B, 0x32}, "KAPSCH", false},
    {{0x04, 0xA8, 0x5A, 0x00, 0x0B, 0x33}, "DJI", false},
    {{0x04, 0xC3, 0xE6, 0x90, 0x0B, 0x34}, "EKIN", false},
    {{0x0C, 0x9A, 0xE6, 0x00, 0x0B, 0x35}, "DJI", false},
    {{0x0C, 0xBF, 0x15, 0x00, 0x0B, 0x36}, "GENETEC", false},
    {{0x10, 0x74, 0x6F, 0x00, 0x0B, 0x37}, "MOTOROLA SOL", false},
    {{0x28, 0xA3, 0x31, 0x00, 0x0B, 0x38}, "SIERRA WIRELES", false},
    {{0x2C, 0x42, 0x05, 0x00, 0x0B, 0x39}, "LYTX", false},
    {{0x34, 0xD2, 0x62, 0x00, 0x0B, 0x3A}, "DJI", false},
    {{0x38, 0x1D, 0x14, 0x00, 0x0B, 0x3B}, "SKYDIO", false},
    {{0x48, 0x1C, 0xB9, 0x00, 0x0B, 0x3C}, "DJI", false},
    {{0x48, 0xE3, 0xC3, 0x00, 0x0B, 0x3D}, "JENOPTIK", false},
    {{0x4C, 0xCC, 0x34, 0x00, 0x0B, 0x3E}, "MOTOROLA SOL", false},
    {{0x50, 0x13, 0x9D, 0x00, 0x0B, 0x3F}, "SIERRA WIRELES", false},
    {{0x50, 0xDF, 0x95, 0x00, 0x0B, 0x40}, "LYTX", false},
    {{0x58, 0x94, 0xCF, 0x00, 0x0B, 0x41}, "VERTEX STD LMR", false},
    {{0x58, 0xA7, 0x48, 0x00, 0x0B, 0x42}, "LYTX", false},
    {{0x58, 0xB8, 0x58, 0x00, 0x0B, 0x43}, "DJI", false},
    {{0x60, 0x60, 0x1F, 0x00, 0x0B, 0x44}, "DJI", false},
    {{0x64, 0x69, 0xBC, 0x00, 0x0B, 0x45}, "HYTERA", false},
    {{0x64, 0xCE, 0x6E, 0x00, 0x0B, 0x46}, "SIERRA WIRELES", false},
    {{0x68, 0xDA, 0x73, 0xB0, 0x0B, 0x47}, "GAMBER-JOHNSON", false},
    {{0x70, 0x1A, 0xD5, 0x00, 0x0B, 0x48}, "AVIGILON ALTA", false},
    {{0x70, 0xB3, 0xD5, 0x52, 0x1B, 0x49}, "SELEX ES", false},
    {{0x70, 0xB3, 0xD5, 0xF5, 0xEB, 0x4A}, "SELEX ES", false},
    {{0x70, 0xE4, 0x6E, 0x00, 0x0B, 0x4B}, "LYTX", false},
    {{0x84, 0xDB, 0x2F, 0x00, 0x0B, 0x4C}, "SIERRA WIRELES", false},
    {{0x88, 0x29, 0x85, 0x00, 0x0B, 0x4D}, "DJI", false},
    {{0x8C, 0x58, 0x23, 0x00, 0x0B, 0x4E}, "DJI", false},
    {{0x94, 0x7B, 0xBE, 0x00, 0x0B, 0x4F}, "UBICQUIA", false},
    {{0x9C, 0x06, 0x6E, 0x00, 0x0B, 0x50}, "HYTERA", false},
    {{0x9C, 0x86, 0x2B, 0x00, 0x0B, 0x51}, "MOTOROLA SOL", false},
    {{0xA4, 0x14, 0xF2, 0x00, 0x0B, 0x52}, "GENETEC", false},
    {{0xB8, 0xE2, 0x8C, 0x00, 0x0B, 0x53}, "MOTOROLA SOL", false},
    {{0xBC, 0xAD, 0x90, 0x00, 0x0B, 0x54}, "KYMETA", false},
    {{0xCC, 0x93, 0x4A, 0x00, 0x0B, 0x55}, "SIERRA WIRELES", false},
    {{0xE0, 0xA7, 0x00, 0x00, 0x0B, 0x56}, "VERKADA", false},
    {{0xE0, 0xDA, 0xDC, 0x00, 0x0B, 0x57}, "JVC KENWOOD", false},
    {{0xE4, 0x1E, 0x0A, 0xB0, 0x0B, 0x58}, "SAFETY VISION", false},
    {{0xE4, 0x7A, 0x2C, 0x00, 0x0B, 0x59}, "DJI", false},
    {{0xF4, 0x69, 0xD5, 0x70, 0x0B, 0x5A}, "ROSCO VISION", false},
    // Added for Lookout's rules at dede2dc: cameras, drone makers, vehicle routers, L-3.
    {{0x20, 0x1F, 0x55, 0x00, 0x0B, 0x5B}, "DJI OSMO", true},
    {{0x04, 0x41, 0x69, 0x00, 0x0B, 0x5C}, "GOPRO", true},
    {{0x04, 0x57, 0x47, 0x00, 0x0B, 0x5D}, "GOPRO", true},
    {{0x24, 0x74, 0xF7, 0x00, 0x0B, 0x5E}, "GOPRO", true},
    {{0xAC, 0x04, 0xAA, 0x00, 0x0B, 0x5F}, "GOPRO", true},
    {{0xD4, 0x32, 0x60, 0x00, 0x0B, 0x60}, "GOPRO", true},
    {{0xD4, 0xD9, 0x19, 0x00, 0x0B, 0x61}, "GOPRO", true},
    {{0xD8, 0x96, 0x85, 0x00, 0x0B, 0x62}, "GOPRO", true},
    {{0xF4, 0xDD, 0x9E, 0x00, 0x0B, 0x63}, "GOPRO", true},
    {{0xF0, 0x55, 0x82, 0x00, 0x0B, 0x64}, "INSTA360", true},
    {{0x44, 0x27, 0xF3, 0x00, 0x0B, 0x65}, "70MAI", true},
    {{0xB8, 0x59, 0xC8, 0x00, 0x0B, 0x66}, "70MAI", true},
    {{0x00, 0x25, 0x42, 0x00, 0x0B, 0x67}, "BLACKVUE", true},
    {{0x54, 0x91, 0xAF, 0x40, 0x0B, 0x68}, "DDPAI", true},
    {{0xC4, 0xA5, 0x59, 0x10, 0x0B, 0x69}, "MOTIVE", true},
    {{0xCC, 0xC2, 0x61, 0x30, 0x0B, 0x6A}, "NETRADYNE", true},
    {{0xC4, 0xF1, 0x22, 0x00, 0x0B, 0x6B}, "NEXAR", true},
    {{0x00, 0x1F, 0x4F, 0x00, 0x0B, 0x6C}, "THINKWARE", true},
    {{0x00, 0x0F, 0x7C, 0x00, 0x0B, 0x6D}, "ACTI", false},
    {{0x00, 0x65, 0x1E, 0x00, 0x0B, 0x6E}, "AMCREST", false},
    {{0x34, 0x46, 0x63, 0x20, 0x0B, 0x6F}, "AMCREST", false},
    {{0x9C, 0x8E, 0xCD, 0x00, 0x0B, 0x70}, "AMCREST", false},
    {{0xA0, 0x60, 0x32, 0x00, 0x0B, 0x71}, "AMCREST", false},
    {{0x48, 0x62, 0x64, 0x00, 0x0B, 0x72}, "ARLO", false},
    {{0xA4, 0x11, 0x62, 0x00, 0x0B, 0x73}, "ARLO", false},
    {{0xFC, 0x9C, 0x98, 0x00, 0x0B, 0x74}, "ARLO", false},
    {{0x00, 0x40, 0x8C, 0x00, 0x0B, 0x75}, "AXIS", false},
    {{0xAC, 0xCC, 0x8E, 0x00, 0x0B, 0x76}, "AXIS", false},
    {{0xB8, 0xA4, 0x4F, 0x00, 0x0B, 0x77}, "AXIS", false},
    {{0xE8, 0x27, 0x25, 0x00, 0x0B, 0x78}, "AXIS", false},
    {{0x3C, 0xA0, 0x70, 0x00, 0x0B, 0x79}, "BLINK", false},
    {{0x70, 0xAD, 0x43, 0x00, 0x0B, 0x7A}, "BLINK", false},
    {{0x74, 0x13, 0x48, 0x00, 0x0B, 0x7B}, "BLINK", false},
    {{0x74, 0xAB, 0x93, 0x00, 0x0B, 0x7C}, "BLINK", false},
    {{0xC8, 0x19, 0xD8, 0x00, 0x0B, 0x7D}, "BLINK", false},
    {{0xF0, 0x74, 0xC1, 0x00, 0x0B, 0x7E}, "BLINK", false},
    {{0xA8, 0xDC, 0x5A, 0x00, 0x0B, 0x7F}, "DIGITAL WDOG", false},
    {{0x64, 0x33, 0xB5, 0x40, 0x0B, 0x80}, "EAGLE EYE", false},
    {{0x00, 0x13, 0xE2, 0x00, 0x0B, 0x81}, "GEOVISION", false},
    {{0x00, 0x09, 0x18, 0x00, 0x0B, 0x82}, "HANWHA", false},
    {{0x44, 0xB4, 0x23, 0x00, 0x0B, 0x83}, "HANWHA", false},
    {{0xE4, 0x30, 0x22, 0x00, 0x0B, 0x84}, "HANWHA", false},
    {{0xA0, 0xFF, 0x0C, 0x00, 0x0B, 0x85}, "HIKVISION", false},
    {{0xD4, 0x2D, 0xC5, 0x00, 0x0B, 0x86}, "I-PRO", false},
    {{0x00, 0x03, 0x22, 0x00, 0x0B, 0x87}, "IDIS", false},
    {{0x00, 0x0F, 0xFC, 0x00, 0x0B, 0x88}, "LILIN", false},
    {{0x00, 0x1F, 0x54, 0x00, 0x0B, 0x89}, "LOREX", false},
    {{0x00, 0x10, 0xBE, 0x00, 0x0B, 0x8A}, "MARCH NETWORKS", false},
    {{0x00, 0x12, 0x81, 0x00, 0x0B, 0x8B}, "MARCH NETWORKS", false},
    {{0x00, 0x03, 0xC5, 0x00, 0x0B, 0x8C}, "MOBOTIX", false},
    {{0xEC, 0x71, 0xDB, 0x00, 0x0B, 0x8D}, "REOLINK", false},
    {{0xCC, 0x47, 0xBD, 0x00, 0x0B, 0x8E}, "RHOMBUS", false},
    {{0x00, 0xB4, 0x63, 0x00, 0x0B, 0x8F}, "RING", false},
    {{0x18, 0x7F, 0x88, 0x00, 0x0B, 0x90}, "RING", false},
    {{0x24, 0x2B, 0xD6, 0x00, 0x0B, 0x91}, "RING", false},
    {{0x34, 0x3E, 0xA4, 0x00, 0x0B, 0x92}, "RING", false},
    {{0x50, 0xE4, 0x67, 0x00, 0x0B, 0x93}, "RING", false},
    {{0x54, 0xE0, 0x19, 0x00, 0x0B, 0x94}, "RING", false},
    {{0x5C, 0x47, 0x5E, 0x00, 0x0B, 0x95}, "RING", false},
    {{0x64, 0x9A, 0x63, 0x00, 0x0B, 0x96}, "RING", false},
    {{0x90, 0x48, 0x6C, 0x00, 0x0B, 0x97}, "RING", false},
    {{0x9C, 0x76, 0x13, 0x00, 0x0B, 0x98}, "RING", false},
    {{0xAC, 0x9F, 0xC3, 0x00, 0x0B, 0x99}, "RING", false},
    {{0xC4, 0xDB, 0xAD, 0x00, 0x0B, 0x9A}, "RING", false},
    {{0xCC, 0x3B, 0xFB, 0x00, 0x0B, 0x9B}, "RING", false},
    {{0x68, 0xF0, 0xD0, 0x00, 0x0B, 0x9C}, "SKYBELL", false},
    {{0x9C, 0x54, 0xDA, 0x00, 0x0B, 0x9D}, "SKYBELL", false},
    {{0xD0, 0xC1, 0x93, 0x00, 0x0B, 0x9E}, "SKYBELL", false},
    {{0x5C, 0xF2, 0x07, 0x00, 0x0B, 0x9F}, "SPECO", false},
    {{0x0C, 0x0E, 0xC1, 0x40, 0x0B, 0xA0}, "SWANN", false},
    {{0xBC, 0x51, 0xFE, 0x00, 0x0B, 0xA1}, "SWANN", false},
    {{0x3C, 0xDA, 0x6D, 0x00, 0x0B, 0xA2}, "TIANDY", false},
    {{0xBC, 0x51, 0x6C, 0x00, 0x0B, 0xA3}, "TIANDY", false},
    {{0xE4, 0xE6, 0x6C, 0x00, 0x0B, 0xA4}, "TIANDY", false},
    {{0x14, 0xBA, 0x88, 0x00, 0x0B, 0xA5}, "UNIVIEW", false},
    {{0x48, 0xEA, 0x63, 0x00, 0x0B, 0xA6}, "UNIVIEW", false},
    {{0x6C, 0xF1, 0x7E, 0x00, 0x0B, 0xA7}, "UNIVIEW", false},
    {{0x88, 0x26, 0x3F, 0x00, 0x0B, 0xA8}, "UNIVIEW", false},
    {{0xC4, 0x79, 0x05, 0x00, 0x0B, 0xA9}, "UNIVIEW", false},
    {{0x00, 0x02, 0xD1, 0x00, 0x0B, 0xAA}, "VIVOTEK", false},
    {{0x2C, 0xAA, 0x8E, 0x00, 0x0B, 0xAB}, "WYZE", false},
    {{0x7C, 0x78, 0xB2, 0x00, 0x0B, 0xAC}, "WYZE", false},
    {{0x80, 0x48, 0x2C, 0x00, 0x0B, 0xAD}, "WYZE", false},
    {{0xA4, 0xDA, 0x22, 0x20, 0x0B, 0xAE}, "WYZE", false},
    {{0xD0, 0x3F, 0x27, 0x00, 0x0B, 0xAF}, "WYZE", false},
    {{0xF0, 0xC8, 0x8B, 0x00, 0x0B, 0xB0}, "WYZE", false},
    {{0x04, 0x5C, 0x06, 0x00, 0x0B, 0xB1}, "ZMODO", false},
    {{0xEC, 0x5B, 0xCD, 0xE0, 0x0B, 0xB2}, "AUTEL", false},
    {{0x34, 0x91, 0xF0, 0x00, 0x0B, 0xB3}, "DJI", false},
    {{0x4C, 0x43, 0xF6, 0x00, 0x0B, 0xB4}, "DJI", false},
    {{0x9C, 0x5A, 0x8A, 0x00, 0x0B, 0xB5}, "DJI", false},
    {{0xC8, 0xA1, 0x62, 0x00, 0x0B, 0xB6}, "DJI", false},
    {{0xEC, 0x72, 0xF7, 0x00, 0x0B, 0xB7}, "DJI", false},
    {{0x00, 0x12, 0x1C, 0x00, 0x0B, 0xB8}, "PARROT", false},
    {{0x00, 0x26, 0x7E, 0x00, 0x0B, 0xB9}, "PARROT", false},
    {{0x90, 0x03, 0xB7, 0x00, 0x0B, 0xBA}, "PARROT", false},
    {{0x90, 0x3A, 0xE6, 0x00, 0x0B, 0xBB}, "PARROT", false},
    {{0xA0, 0x14, 0x3D, 0x00, 0x0B, 0xBC}, "PARROT", false},
    {{0x00, 0x15, 0xFF, 0x00, 0x0B, 0xBD}, "INSEEGO", false},
    {{0x18, 0xEE, 0x86, 0x00, 0x0B, 0xBE}, "INSEEGO", false},
    {{0x28, 0x80, 0xA2, 0x00, 0x0B, 0xBF}, "INSEEGO", false},
    {{0x78, 0x0C, 0x71, 0x00, 0x0B, 0xC0}, "INSEEGO", false},
    {{0xE0, 0x86, 0x14, 0x00, 0x0B, 0xC1}, "INSEEGO", false},
    {{0x00, 0x11, 0x6E, 0x00, 0x0B, 0xC2}, "PEPLINK", false},
    {{0x00, 0x1A, 0xDD, 0x00, 0x0B, 0xC3}, "PEPLINK", false},
    {{0x10, 0x56, 0xCA, 0x00, 0x0B, 0xC4}, "PEPLINK", false},
    {{0x6C, 0xA3, 0xD3, 0x00, 0x0B, 0xC5}, "PEPLINK", false},
    {{0xA8, 0xC0, 0xEA, 0x00, 0x0B, 0xC6}, "PEPLINK", false},
    {{0xD4, 0x13, 0xF8, 0x00, 0x0B, 0xC7}, "PEPLINK", false},
    {{0x00, 0x50, 0xC2, 0x6D, 0xCB, 0xC8}, "L3 MOBILEVIS", true},
    {{0x00, 0x50, 0xC2, 0xA4, 0xBB, 0xC9}, "L3 MOBILEVIS", true},
    // Added for Lookout's rules at ce063c2.
    {{0x0C, 0xFA, 0x22, 0x00, 0x0B, 0xCA}, "FLIPPER", true},
    {{0xAC, 0x61, 0x1E, 0x00, 0x0B, 0xCB}, "DJI OSMO", true},
    {{0x00, 0x18, 0xC2, 0x00, 0x0B, 0xCC}, "FIRETIDE", false},
    {{0xB0, 0x30, 0xC8, 0x00, 0x0B, 0xCD}, "TEAL DRONES", false},
    // Lookout's list after 0.11.2: Axon's second block, a plate reader's maker, a maker of police drones.
    {{0xD8, 0x1F, 0x65, 0x00, 0x0B, 0xCE}, "AXON", true},
    {{0x00, 0x1D, 0x4D, 0x00, 0x0B, 0xCF}, "ADAPTIVE RECOG", true},
    {{0x14, 0xDD, 0x48, 0x00, 0x0B, 0xD0}, "SHIELD AI", true},
    {{0xE0, 0xB6, 0xF5, 0x80, 0x0B, 0xD1}, "YUNEEC", true},
    {{0x00, 0x22, 0xE2, 0x00, 0x0B, 0xD2}, "WABTEC", false},
    {{0x40, 0x40, 0x6B, 0x00, 0x0B, 0xD3}, "ICOMERA", false},
    {{0x40, 0x40, 0x6C, 0x00, 0x0B, 0xD4}, "ICOMERA", false},
    {{0x44, 0xF8, 0x49, 0x00, 0x0B, 0xD5}, "UNION PACIFIC", false},
    {{0x40, 0xBD, 0x9E, 0x00, 0x0B, 0xD6}, "PHYSIO-CONTROL", false},
    {{0x00, 0x00, 0xA5, 0x00, 0x0B, 0xD7}, "TATTILE", true},
    {{0x00, 0x20, 0x31, 0x00, 0x0B, 0xD8}, "TATTILE", true},
    {{0x00, 0x20, 0xB3, 0x00, 0x0B, 0xD9}, "TATTILE", true},
    {{0x00, 0x40, 0x75, 0x00, 0x0B, 0xDA}, "TATTILE", true},
    {{0x00, 0x40, 0x8E, 0x00, 0x0B, 0xDB}, "TATTILE", true},
    {{0x00, 0x50, 0xC2, 0x0B, 0xDB, 0xDC}, "TATTILE", true},
    {{0x00, 0x50, 0xC2, 0x1F, 0x2B, 0xDD}, "TATTILE", true},
    {{0x00, 0x50, 0xC2, 0x26, 0x1B, 0xDE}, "TATTILE", true},
    {{0x00, 0x50, 0xC2, 0x28, 0xEB, 0xDF}, "TATTILE", true},
    {{0x00, 0x50, 0xC2, 0x36, 0x4B, 0xE0}, "TATTILE", true},
    {{0x00, 0x50, 0xC2, 0x46, 0x1B, 0xE1}, "TATTILE", true},
    {{0x00, 0x50, 0xC2, 0x52, 0x8B, 0xE2}, "TATTILE", true},
    {{0x00, 0x50, 0xC2, 0x61, 0x3B, 0xE3}, "TATTILE", true},
    {{0x00, 0x50, 0xC2, 0x73, 0x9B, 0xE4}, "TATTILE", true},
    {{0x00, 0x50, 0xC2, 0x7B, 0x7B, 0xE5}, "TATTILE", true},
    {{0x00, 0x50, 0xC2, 0x8C, 0x7B, 0xE6}, "TATTILE", true},
    {{0x00, 0x50, 0xC2, 0x9C, 0x1B, 0xE7}, "TATTILE", true},
    {{0x00, 0x50, 0xC2, 0xBE, 0x1B, 0xE8}, "TATTILE", true},
    {{0x00, 0x50, 0xC2, 0xD8, 0x1B, 0xE9}, "TATTILE", true},
    {{0x00, 0x50, 0xC2, 0xE5, 0x0B, 0xEA}, "TATTILE", true},
    {{0x00, 0x50, 0xC2, 0xF7, 0x9B, 0xEB}, "TATTILE", true},
    {{0x00, 0x60, 0x4F, 0x00, 0x0B, 0xEC}, "TATTILE", true},
    {{0x00, 0x80, 0x46, 0x00, 0x0B, 0xED}, "TATTILE", true},
    {{0x00, 0x90, 0x43, 0x00, 0x0B, 0xEE}, "TATTILE", true},
    {{0x00, 0x90, 0x8B, 0x00, 0x0B, 0xEF}, "TATTILE", true},
    {{0x00, 0xA0, 0x80, 0x00, 0x0B, 0xF0}, "TATTILE", true},
    {{0x40, 0xD8, 0x55, 0x07, 0x1B, 0xF1}, "TATTILE", true},
    {{0x40, 0xD8, 0x55, 0x13, 0x3B, 0xF2}, "TATTILE", true},
    {{0x70, 0xB3, 0xD5, 0x0D, 0x6B, 0xF3}, "TATTILE", true},
    {{0x70, 0xB3, 0xD5, 0x2C, 0xAB, 0xF4}, "TATTILE", true},
    {{0x70, 0xB3, 0xD5, 0x2F, 0x6B, 0xF5}, "TATTILE", true},
    {{0x70, 0xB3, 0xD5, 0x32, 0x3B, 0xF6}, "TATTILE", true},
    {{0x70, 0xB3, 0xD5, 0x41, 0x2B, 0xF7}, "TATTILE", true},
    {{0x70, 0xB3, 0xD5, 0x48, 0xBB, 0xF8}, "TATTILE", true},
    {{0x70, 0xB3, 0xD5, 0x5C, 0x4B, 0xF9}, "TATTILE", true},
    {{0x70, 0xB3, 0xD5, 0x82, 0x5B, 0xFA}, "TATTILE", true},
    {{0x70, 0xB3, 0xD5, 0x88, 0x1B, 0xFB}, "TATTILE", true},
    {{0x70, 0xB3, 0xD5, 0x8A, 0xAB, 0xFC}, "TATTILE", true},
    {{0x70, 0xB3, 0xD5, 0x8F, 0x3B, 0xFD}, "TATTILE", true},
    {{0x70, 0xB3, 0xD5, 0x93, 0x7B, 0xFE}, "TATTILE", true},
    {{0x70, 0xB3, 0xD5, 0x96, 0x7B, 0xFF}, "TATTILE", true},
    {{0x70, 0xB3, 0xD5, 0xAC, 0xBB, 0x00}, "TATTILE", true},
    {{0x70, 0xB3, 0xD5, 0xAF, 0x4B, 0x01}, "TATTILE", true},
    {{0x70, 0xB3, 0xD5, 0xB2, 0x1B, 0x02}, "TATTILE", true},
    {{0x70, 0xB3, 0xD5, 0xC7, 0xFB, 0x03}, "TATTILE", true},
    {{0x70, 0xB3, 0xD5, 0xEC, 0x5B, 0x04}, "TATTILE", true},
    {{0x70, 0xB3, 0xD5, 0xEE, 0xFB, 0x05}, "TATTILE", true},
    {{0xDC, 0x4A, 0x9E, 0x60, 0x0B, 0x06}, "TATTILE", true},
};

inline constexpr Profile profiles[] = {
    {1, "FLIPPER 3082",     "FLIPPER",  0x3082},
    {2, "FIND MY",     "FIND MY",  0, 0x004C, 0x1219},
    {3, "TILE FEED",   "TILE A",   0xFEED},
    {4, "TILE FEEC",   "TILE B",   0xFEEC},
    {5, "TILE FD84",   "TILE C",   0xFD84},
    {6, "SMARTTAG",    "SMARTTAG", 0xFD5A},
    {7, "BATTERY",     "BATTERY",  0x180F},
    {8, "MAKER ONLY",  "MAKER",    0, 0x004C},
    {9,  "AXON FC81",  "AXON A", 0xFC81},
    {10, "AXON FE6B",  "AXON B", 0xFE6B},
    {11, "AXON FE6C",  "AXON C", 0xFE6C},
    {12, "AXON MAKER", "AXON M", 0, 0x034D},
    {13, "AXON NAME",  "Axon Device", 0},
    {14, "NAME CTRL",  "Axon DevicX", 0},
    {15, "SVC CTRL",   "SERVICE", 0xFC80},
    {16, "FLOCK BLE",  "Flock", 0},
    {17, "FLOCK CTRL", "FlocX", 0},
    {18, "FLIPPER NAME", "Flipper", 0},
    {19, "MESHTASTIC", "Meshtastic", 0},
    {20, "WARDRIVEESP", "WardriveESP", 0},
    {21, "FLIPPER 3081", "FLIPPER 3081", 0x3081},
    {22, "FLIPPER 3083", "FLIPPER 3083", 0x3083},
    {23, "BODYWORN", "BodyWorn", 0},
    {24, "TRACKER FCB2", "TRACKER FCB2", 0xFCB2},
    {25, "TRACKER FE33", "TRACKER FE33", 0xFE33},
    {26, "TRACKER FE65", "TRACKER FE65", 0xFE65},
    {27, "TRACKER 08C3", "TRACKER 08C3", 0, 0x08C3},
    {28, "DRONE FFFA", "DRONE FFFA", 0xFFFA},
    {29, "GLASSES FD5F", "GLASSES FD5F", 0xFD5F},
    {30, "GLASSES 0D53", "GLASSES 0D53", 0, 0x0D53},
    {31, "GLASSES 03C2", "GLASSES 03C2", 0, 0x03C2},
    {32, "GLASSES 060C", "GLASSES 060C", 0, 0x060C},
    {33, "GLASSES FE45", "GLASSES FE45", 0xFE45},
    {34, "SENSOR 3100", "SENSOR 3100", 0x3100},
    {35, "SENSOR 3200", "SENSOR 3200", 0x3200},
    {36, "SENSOR 3300", "SENSOR 3300", 0x3300},
    {37, "SENSOR 3400", "SENSOR 3400", 0x3400},
    {38, "SENSOR 3500", "SENSOR 3500", 0x3500},
    {39, "EF JOHNSON", "EF JOHNSON", 0, 0, 0, efJohnsonBenchAddress},
    {40, "UTILITY A", "UTILITY A", 0, 0, 0, utilityBenchA},
    {41, "UTILITY B", "UTILITY B", 0, 0, 0, utilityBenchB},
    {42, "AIRLINK", "AIRLINK", 0, 0, 0, airLinkBenchAddress},
    {43, "SEON DESIGN", "SEON DESIGN", 0, 0, 0, seonBenchAddress},
    {44, "WATCHGUARD VID 1", "V00", 0, 0, 0, vendorCases[0].address},
    {45, "DIGITAL ALLY 1", "V01", 0, 0, 0, vendorCases[1].address},
    {46, "DIGITAL BARR 1", "V02", 0, 0, 0, vendorCases[2].address},
    {47, "AXON 1", "V03", 0, 0, 0, vendorCases[3].address},
    {48, "CRADLEPOINT 1", "V04", 0, 0, 0, vendorCases[4].address},
    {49, "REDFLEX 1", "V05", 0, 0, 0, vendorCases[5].address},
    {50, "CRADLEPOINT 2", "V06", 0, 0, 0, vendorCases[6].address},
    {51, "FEDERAL SIGNAL 1", "V07", 0, 0, 0, vendorCases[7].address},
    {52, "STALKER RADAR 1", "V08", 0, 0, 0, vendorCases[8].address},
    {53, "SAMSARA 1", "V09", 0, 0, 0, vendorCases[9].address},
    {54, "L3 MOBILEVIS 1", "V10", 0, 0, 0, vendorCases[10].address},
    {55, "ZEPCAM 1", "V11", 0, 0, 0, vendorCases[11].address},
    {56, "KUSTOM SIGNALS 1", "V12", 0, 0, 0, vendorCases[12].address},
    {57, "DECATUR ELEC 1", "V13", 0, 0, 0, vendorCases[13].address},
    {58, "ELSAG 1", "V14", 0, 0, 0, vendorCases[14].address},
    {59, "PERCEPTICS 1", "V15", 0, 0, 0, vendorCases[15].address},
    {60, "PRO-VISION 1", "V16", 0, 0, 0, vendorCases[16].address},
    {61, "FLOCK SAFETY 1", "V17", 0, 0, 0, vendorCases[17].address},
    {62, "SAMSARA 2", "V18", 0, 0, 0, vendorCases[18].address},
    {63, "SHOTSPOTTER 1", "V19", 0, 0, 0, vendorCases[19].address},
    {64, "VIEVU 1", "V20", 0, 0, 0, vendorCases[20].address},
    {65, "SAMSARA 3", "V21", 0, 0, 0, vendorCases[21].address},
    {66, "HARRIS 1", "V22", 0, 0, 0, vendorCases[22].address},
    {67, "JENOPTIK 1", "V23", 0, 0, 0, vendorCases[23].address},
    {68, "MOTOROLA SOL 1", "V24", 0, 0, 0, vendorCases[24].address},
    {69, "HARRIS 2", "V25", 0, 0, 0, vendorCases[25].address},
    {70, "EADS TELECOM 1", "V26", 0, 0, 0, vendorCases[26].address},
    {71, "GENETEC 1", "V27", 0, 0, 0, vendorCases[27].address},
    {72, "KENWOOD 1", "V28", 0, 0, 0, vendorCases[28].address},
    {73, "TAIT 1", "V29", 0, 0, 0, vendorCases[29].address},
    {74, "TEAM SIMOCO 1", "V30", 0, 0, 0, vendorCases[30].address},
    {75, "CODAN 1", "V31", 0, 0, 0, vendorCases[31].address},
    {76, "CODAN RADIO 1", "V32", 0, 0, 0, vendorCases[32].address},
    {77, "SELEX COMMS 1", "V33", 0, 0, 0, vendorCases[33].address},
    {78, "NEOLOGY 1", "V34", 0, 0, 0, vendorCases[34].address},
    {79, "HARRIS 3", "V35", 0, 0, 0, vendorCases[35].address},
    {80, "MOTOROLA SOL 2", "V36", 0, 0, 0, vendorCases[36].address},
    {81, "SIMOCO 1", "V37", 0, 0, 0, vendorCases[37].address},
    {82, "SEPURA 1", "V38", 0, 0, 0, vendorCases[38].address},
    {83, "MOTOROLA SOL 3", "V39", 0, 0, 0, vendorCases[39].address},
    {84, "HAVIS 1", "V40", 0, 0, 0, vendorCases[40].address},
    {85, "SAFETY VISION 1", "V41", 0, 0, 0, vendorCases[41].address},
    {86, "AIRBUS D&S 1", "V42", 0, 0, 0, vendorCases[42].address},
    {87, "IN MOTION TECH 1", "V43", 0, 0, 0, vendorCases[43].address},
    {88, "THALES 1", "V44", 0, 0, 0, vendorCases[44].address},
    {89, "ELSAG DATAMAT 1", "V45", 0, 0, 0, vendorCases[45].address},
    {90, "GENETEC 2", "V46", 0, 0, 0, vendorCases[46].address},
    {91, "ICOM 1", "V47", 0, 0, 0, vendorCases[47].address},
    {92, "SIERRA WIRELES 1", "V48", 0, 0, 0, vendorCases[48].address},
    {93, "GENETEC 3", "V49", 0, 0, 0, vendorCases[49].address},
    {94, "KAPSCH 1", "V50", 0, 0, 0, vendorCases[50].address},
    {95, "DJI 1", "V51", 0, 0, 0, vendorCases[51].address},
    {96, "EKIN 1", "V52", 0, 0, 0, vendorCases[52].address},
    {97, "DJI 2", "V53", 0, 0, 0, vendorCases[53].address},
    {98, "GENETEC 4", "V54", 0, 0, 0, vendorCases[54].address},
    {99, "MOTOROLA SOL 4", "V55", 0, 0, 0, vendorCases[55].address},
    {100, "SIERRA WIRELES 2", "V56", 0, 0, 0, vendorCases[56].address},
    {101, "LYTX 1", "V57", 0, 0, 0, vendorCases[57].address},
    {102, "DJI 3", "V58", 0, 0, 0, vendorCases[58].address},
    {103, "SKYDIO 1", "V59", 0, 0, 0, vendorCases[59].address},
    {104, "DJI 4", "V60", 0, 0, 0, vendorCases[60].address},
    {105, "JENOPTIK 2", "V61", 0, 0, 0, vendorCases[61].address},
    {106, "MOTOROLA SOL 5", "V62", 0, 0, 0, vendorCases[62].address},
    {107, "SIERRA WIRELES 3", "V63", 0, 0, 0, vendorCases[63].address},
    {108, "LYTX 2", "V64", 0, 0, 0, vendorCases[64].address},
    {109, "VERTEX STD LMR 1", "V65", 0, 0, 0, vendorCases[65].address},
    {110, "LYTX 3", "V66", 0, 0, 0, vendorCases[66].address},
    {111, "DJI 5", "V67", 0, 0, 0, vendorCases[67].address},
    {112, "DJI 6", "V68", 0, 0, 0, vendorCases[68].address},
    {113, "HYTERA 1", "V69", 0, 0, 0, vendorCases[69].address},
    {114, "SIERRA WIRELES 4", "V70", 0, 0, 0, vendorCases[70].address},
    {115, "GAMBER-JOHNSON 1", "V71", 0, 0, 0, vendorCases[71].address},
    {116, "AVIGILON ALTA 1", "V72", 0, 0, 0, vendorCases[72].address},
    {117, "SELEX ES 1", "V73", 0, 0, 0, vendorCases[73].address},
    {118, "SELEX ES 2", "V74", 0, 0, 0, vendorCases[74].address},
    {119, "LYTX 4", "V75", 0, 0, 0, vendorCases[75].address},
    {120, "SIERRA WIRELES 5", "V76", 0, 0, 0, vendorCases[76].address},
    {121, "DJI 7", "V77", 0, 0, 0, vendorCases[77].address},
    {122, "DJI 8", "V78", 0, 0, 0, vendorCases[78].address},
    {123, "UBICQUIA 1", "V79", 0, 0, 0, vendorCases[79].address},
    {124, "HYTERA 2", "V80", 0, 0, 0, vendorCases[80].address},
    {125, "MOTOROLA SOL 6", "V81", 0, 0, 0, vendorCases[81].address},
    {126, "GENETEC CTRL", "V82", 0, 0, 0, vendorCases[82].address},
    {127, "MOTOROLA SOL 7", "V83", 0, 0, 0, vendorCases[83].address},
    {128, "KYMETA 1", "V84", 0, 0, 0, vendorCases[84].address},
    {129, "SIERRA WIRELES 6", "V85", 0, 0, 0, vendorCases[85].address},
    {130, "VERKADA 1", "V86", 0, 0, 0, vendorCases[86].address},
    {131, "JVC KENWOOD 1", "V87", 0, 0, 0, vendorCases[87].address},
    {132, "SAFETY VISION 2", "V88", 0, 0, 0, vendorCases[88].address},
    {133, "DJI 9", "V89", 0, 0, 0, vendorCases[89].address},
    {134, "ROSCO VISION 1", "V90", 0, 0, 0, vendorCases[90].address},
    {135, "DJI OSMO 1", "V91", 0, 0, 0, vendorCases[91].address},
    {136, "GOPRO 1", "V92", 0, 0, 0, vendorCases[92].address},
    {137, "GOPRO 2", "V93", 0, 0, 0, vendorCases[93].address},
    {138, "GOPRO 3", "V94", 0, 0, 0, vendorCases[94].address},
    {139, "GOPRO 4", "V95", 0, 0, 0, vendorCases[95].address},
    {140, "GOPRO 5", "V96", 0, 0, 0, vendorCases[96].address},
    {141, "GOPRO 6", "V97", 0, 0, 0, vendorCases[97].address},
    {142, "GOPRO 7", "V98", 0, 0, 0, vendorCases[98].address},
    {143, "GOPRO 8", "V99", 0, 0, 0, vendorCases[99].address},
    {144, "INSTA360 1", "V100", 0, 0, 0, vendorCases[100].address},
    {145, "70MAI 1", "V101", 0, 0, 0, vendorCases[101].address},
    {146, "70MAI 2", "V102", 0, 0, 0, vendorCases[102].address},
    {147, "BLACKVUE 1", "V103", 0, 0, 0, vendorCases[103].address},
    {148, "DDPAI 1", "V104", 0, 0, 0, vendorCases[104].address},
    {149, "MOTIVE 1", "V105", 0, 0, 0, vendorCases[105].address},
    {150, "NETRADYNE 1", "V106", 0, 0, 0, vendorCases[106].address},
    {151, "NEXAR 1", "V107", 0, 0, 0, vendorCases[107].address},
    {152, "THINKWARE 1", "V108", 0, 0, 0, vendorCases[108].address},
    {153, "ACTI 1", "V109", 0, 0, 0, vendorCases[109].address},
    {154, "AMCREST 1", "V110", 0, 0, 0, vendorCases[110].address},
    {155, "AMCREST 2", "V111", 0, 0, 0, vendorCases[111].address},
    {156, "AMCREST 3", "V112", 0, 0, 0, vendorCases[112].address},
    {157, "AMCREST 4", "V113", 0, 0, 0, vendorCases[113].address},
    {158, "ARLO 1", "V114", 0, 0, 0, vendorCases[114].address},
    {159, "ARLO 2", "V115", 0, 0, 0, vendorCases[115].address},
    {160, "ARLO 3", "V116", 0, 0, 0, vendorCases[116].address},
    {161, "AXIS 1", "V117", 0, 0, 0, vendorCases[117].address},
    {162, "AXIS 2", "V118", 0, 0, 0, vendorCases[118].address},
    {163, "AXIS 3", "V119", 0, 0, 0, vendorCases[119].address},
    {164, "AXIS 4", "V120", 0, 0, 0, vendorCases[120].address},
    {165, "BLINK 1", "V121", 0, 0, 0, vendorCases[121].address},
    {166, "BLINK 2", "V122", 0, 0, 0, vendorCases[122].address},
    {167, "BLINK 3", "V123", 0, 0, 0, vendorCases[123].address},
    {168, "BLINK 4", "V124", 0, 0, 0, vendorCases[124].address},
    {169, "BLINK 5", "V125", 0, 0, 0, vendorCases[125].address},
    {170, "BLINK 6", "V126", 0, 0, 0, vendorCases[126].address},
    {171, "DIGITAL WDOG 1", "V127", 0, 0, 0, vendorCases[127].address},
    {172, "EAGLE EYE 1", "V128", 0, 0, 0, vendorCases[128].address},
    {173, "GEOVISION 1", "V129", 0, 0, 0, vendorCases[129].address},
    {174, "HANWHA 1", "V130", 0, 0, 0, vendorCases[130].address},
    {175, "HANWHA 2", "V131", 0, 0, 0, vendorCases[131].address},
    {176, "HANWHA 3", "V132", 0, 0, 0, vendorCases[132].address},
    {177, "HIKVISION 1", "V133", 0, 0, 0, vendorCases[133].address},
    {178, "I-PRO 1", "V134", 0, 0, 0, vendorCases[134].address},
    {179, "IDIS 1", "V135", 0, 0, 0, vendorCases[135].address},
    {180, "LILIN 1", "V136", 0, 0, 0, vendorCases[136].address},
    {181, "LOREX 1", "V137", 0, 0, 0, vendorCases[137].address},
    {182, "MARCH NETWORKS 1", "V138", 0, 0, 0, vendorCases[138].address},
    {183, "MARCH NETWORKS 2", "V139", 0, 0, 0, vendorCases[139].address},
    {184, "MOBOTIX 1", "V140", 0, 0, 0, vendorCases[140].address},
    {185, "REOLINK 1", "V141", 0, 0, 0, vendorCases[141].address},
    {186, "RHOMBUS 1", "V142", 0, 0, 0, vendorCases[142].address},
    {187, "RING 1", "V143", 0, 0, 0, vendorCases[143].address},
    {188, "RING 2", "V144", 0, 0, 0, vendorCases[144].address},
    {189, "RING 3", "V145", 0, 0, 0, vendorCases[145].address},
    {190, "RING 4", "V146", 0, 0, 0, vendorCases[146].address},
    {191, "RING 5", "V147", 0, 0, 0, vendorCases[147].address},
    {192, "RING 6", "V148", 0, 0, 0, vendorCases[148].address},
    {193, "RING 7", "V149", 0, 0, 0, vendorCases[149].address},
    {194, "RING 8", "V150", 0, 0, 0, vendorCases[150].address},
    {195, "RING 9", "V151", 0, 0, 0, vendorCases[151].address},
    {196, "RING 10", "V152", 0, 0, 0, vendorCases[152].address},
    {197, "RING 11", "V153", 0, 0, 0, vendorCases[153].address},
    {198, "RING 12", "V154", 0, 0, 0, vendorCases[154].address},
    {199, "RING 13", "V155", 0, 0, 0, vendorCases[155].address},
    {200, "SKYBELL 1", "V156", 0, 0, 0, vendorCases[156].address},
    {201, "SKYBELL 2", "V157", 0, 0, 0, vendorCases[157].address},
    {202, "SKYBELL 3", "V158", 0, 0, 0, vendorCases[158].address},
    {203, "SPECO 1", "V159", 0, 0, 0, vendorCases[159].address},
    {204, "SWANN 1", "V160", 0, 0, 0, vendorCases[160].address},
    {205, "SWANN 2", "V161", 0, 0, 0, vendorCases[161].address},
    {206, "TIANDY 1", "V162", 0, 0, 0, vendorCases[162].address},
    {207, "TIANDY 2", "V163", 0, 0, 0, vendorCases[163].address},
    {208, "TIANDY 3", "V164", 0, 0, 0, vendorCases[164].address},
    {209, "UNIVIEW 1", "V165", 0, 0, 0, vendorCases[165].address},
    {210, "UNIVIEW 2", "V166", 0, 0, 0, vendorCases[166].address},
    {211, "UNIVIEW 3", "V167", 0, 0, 0, vendorCases[167].address},
    {212, "UNIVIEW 4", "V168", 0, 0, 0, vendorCases[168].address},
    {213, "UNIVIEW 5", "V169", 0, 0, 0, vendorCases[169].address},
    {214, "VIVOTEK 1", "V170", 0, 0, 0, vendorCases[170].address},
    {215, "WYZE 1", "V171", 0, 0, 0, vendorCases[171].address},
    {216, "WYZE 2", "V172", 0, 0, 0, vendorCases[172].address},
    {217, "WYZE 3", "V173", 0, 0, 0, vendorCases[173].address},
    {218, "WYZE 4", "V174", 0, 0, 0, vendorCases[174].address},
    {219, "WYZE 5", "V175", 0, 0, 0, vendorCases[175].address},
    {220, "WYZE 6", "V176", 0, 0, 0, vendorCases[176].address},
    {221, "ZMODO 1", "V177", 0, 0, 0, vendorCases[177].address},
    {222, "AUTEL 1", "V178", 0, 0, 0, vendorCases[178].address},
    {223, "DJI 10", "V179", 0, 0, 0, vendorCases[179].address},
    {224, "DJI 11", "V180", 0, 0, 0, vendorCases[180].address},
    {225, "DJI 12", "V181", 0, 0, 0, vendorCases[181].address},
    {226, "DJI 13", "V182", 0, 0, 0, vendorCases[182].address},
    {227, "DJI 14", "V183", 0, 0, 0, vendorCases[183].address},
    {228, "PARROT 1", "V184", 0, 0, 0, vendorCases[184].address},
    {229, "PARROT 2", "V185", 0, 0, 0, vendorCases[185].address},
    {230, "PARROT 3", "V186", 0, 0, 0, vendorCases[186].address},
    {231, "PARROT 4", "V187", 0, 0, 0, vendorCases[187].address},
    {232, "PARROT 5", "V188", 0, 0, 0, vendorCases[188].address},
    {233, "INSEEGO 1", "V189", 0, 0, 0, vendorCases[189].address},
    {234, "INSEEGO 2", "V190", 0, 0, 0, vendorCases[190].address},
    {235, "INSEEGO 3", "V191", 0, 0, 0, vendorCases[191].address},
    {236, "INSEEGO 4", "V192", 0, 0, 0, vendorCases[192].address},
    {237, "INSEEGO 5", "V193", 0, 0, 0, vendorCases[193].address},
    {238, "PEPLINK 1", "V194", 0, 0, 0, vendorCases[194].address},
    {239, "PEPLINK 2", "V195", 0, 0, 0, vendorCases[195].address},
    {240, "PEPLINK 3", "V196", 0, 0, 0, vendorCases[196].address},
    {241, "PEPLINK 4", "V197", 0, 0, 0, vendorCases[197].address},
    {242, "PEPLINK 5", "V198", 0, 0, 0, vendorCases[198].address},
    {243, "PEPLINK 6", "V199", 0, 0, 0, vendorCases[199].address},
    {244, "L-3 BODY CAM 1", "V200", 0, 0, 0, vendorCases[200].address},
    {245, "L-3 BODY CAM 2", "V201", 0, 0, 0, vendorCases[201].address},
    {246, "NAME BLACKVUE", "BlackVue", 0, 0, 0, nameCases[0]},
    {247, "NAME VIOFO", "VIOFO", 0, 0, 0, nameCases[1]},
    {248, "NAME 70MAI", "70mai", 0, 0, 0, nameCases[2]},
    {249, "NAME NEXTBASE", "Nextbase", 0, 0, 0, nameCases[3]},
    {250, "NAME THINKWARE", "Thinkware", 0, 0, 0, nameCases[4]},
    {251, "NAME DDPAI", "DDPAI", 0, 0, 0, nameCases[5]},
    {252, "NAME VANTRUE", "Vantrue", 0, 0, 0, nameCases[6]},
    {253, "NAME REXING", "Rexing", 0, 0, 0, nameCases[7]},
    {254, "NAME ROVE", "ROVE_", 0, 0, 0, nameCases[8]},
    {255, "NAME CARDV", "CarDV", 0, 0, 0, nameCases[9]},
    {256, "NAME DASHCAM", "DashCam", 0, 0, 0, nameCases[10]},
    {257, "NAME GOPRO", "GoPro", 0, 0, 0, nameCases[11]},
    {258, "GOPRO 02F2", "GOPRO 02F2", 0x0000, 0x02F2, 0x0000},
    {259, "GOPRO FEA6", "GOPRO FEA6", 0xFEA6, 0x0000, 0x0000},
    {260, "GOPRO FEA5", "GOPRO FEA5", 0xFEA5, 0x0000, 0x0000},
    {261, "INSTA360 10D7", "INSTA 10D7", 0x0000, 0x10D7, 0x0000},
    {262, "INSTA360 1A2B", "INSTA 1A2B", 0x0000, 0x1A2B, 0x0000},
    {263, "LOVENSE LVS", "LVS-", 0x0000, 0x0000, 0x0000},
    {264, "LOVENSE LOVE", "LOVE-", 0x0000, 0x0000, 0x0000},
    {265, "LOVENSE 026C", "TOY 026C", 0x0000, 0x026C, 0xFF21},
    {266, "SATISFYER", "SF ", 0x0000, 0x005D, 0x0000},
    {267, "KIIROO 05A5", "TOY 05A5", 0x0000, 0x05A5, 0x0000},
    {268, "WOWTECH 0285", "TOY 0285", 0x0000, 0x0285, 0x0000},
    {269, "FUN FACTORY 0B51", "TOY 0B51", 0x0000, 0x0B51, 0x0000},
    {270, "OHMIBOD", "OhMiBod", 0x0000, 0x0000, 0x0000},
    {271, "THE HANDY", "The Handy", 0x0000, 0x0000, 0x0000},
    {272, "THE HANDY OHD", "OHD_hw", 0x0000, 0x0000, 0x0000},
    {273, "HISMITH", "HISMITH", 0x0000, 0x0000, 0x0000},
    {274, "KIIROO KEON", "KEON", 0x0000, 0x0000, 0x0000},
    {275, "KIIROO ONYX2", "Onyx2", 0x0000, 0x0000, 0x0000},
    {276, "KIIROO LAUNCH", "Launch", 0x0000, 0x0000, 0x0000},
    // BLE serial modules (HM-10): the maker number its advert begins with, and its default name.
    {277, "SERIAL 4D48", "SER 4D48", 0x0000, 0x4D48, 0x0000},
    {278, "SERIAL HMSOFT", "HMSoft", 0x0000, 0x0000, 0x0000},
    // Google Find Hub tags: data for service 0xFEAA beginning 0x40 or 0x41, and no maker number.
    // With no company, makerData is what the service's data begins with, as Skateboard's
    // bleDataBegins() writes it: the byte, then 0xFF.
    {279, "FIND HUB 40", "HUB 40", 0xFEAA, 0x0000, 0x40FF},
    {280, "FIND HUB 41", "HUB 41", 0xFEAA, 0x0000, 0x41FF},
    // A Flock plate reader's battery pack: by name, by its maker's number, and as the newer ones are said to
    // call themselves, a serial number alone that begins with a date.
    {281, "FLOCK PENGUIN", "Penguin-1234567890", 0},
    {282, "FLOCK EXT", "FS Ext Battery", 0},
    {283, "FLOCK 09C8", "PACK 09C8", 0x0000, 0x09C8},
    {284, "FLOCK SERIAL", "5061700001", 0},
    // Apple's message of a thing away from its owner, with what kind of thing it says it is: makerData is as
    // Skateboard's bleFindMy() keeps it, 0x1280 and the kind.
    {285, "FIND MY AIRTAG", "TAG", 0x0000, 0x004C, 0x1281},
    {286, "FIND MY ITEM", "ITEM", 0x0000, 0x004C, 0x1282},
    {287, "FIND MY AIRPODS", "EARS", 0x0000, 0x004C, 0x1283},
    {288, "APPLE DEVICE", "PHONE", 0x0000, 0x004C, 0x1280},
    {289, "FLIPPER 0E29", "MAKER 0E29", 0x0000, 0x0E29},
    {290, "FLIPPER 3080", "FLIPPER 3080", 0x3080},
    {291, "GLASSES PAIR", "GLASSES AB", 0xFD5F, 0x0D53},
    {292, "GLASSES RAY-BAN", "Ray-Ban", 0},
    {293, "GLASSES OAKLEY", "Oakley", 0},
    {294, "GLASSES 10F9", "GLASSES 10F9", 0x0000, 0x10F9},
    {295, "INSTA360 FC2D", "INSTA FC2D", 0xFC2D},
    {296, "INSTA360 FC2E", "INSTA FC2E", 0xFC2E},
    {297, "INSTA360 FC2F", "INSTA FC2F", 0xFC2F},
    {298, "INSTA360 FC30", "INSTA FC30", 0xFC30},
    {299, "RADIO 04EC", "RADIO 04EC", 0x0000, 0x04EC},
    {300, "RADIO FD8E", "RADIO FD8E", 0xFD8E},
    {301, "RADIO FE04", "RADIO FE04", 0xFE04},
    {302, "DJI 08AA", "DRONE 08AA", 0x0000, 0x08AA},
    {303, "CAMERA FD3A", "CAMERA FD3A", 0xFD3A},
    {304, "CAMERA FD3B", "CAMERA FD3B", 0xFD3B},
    {305, "CAMERA FC2C", "CAMERA FC2C", 0xFC2C},
    {306, "CAMERA 0D5B", "CAMERA 0D5B", 0x0000, 0x0D5B},
    {307, "RECORDER 0FB2", "REC 0FB2", 0x0000, 0x0FB2},
    {308, "PIGVISION", "Pigvision", 0},
    {309, "FLIPPER WI-FI 1", "V202", 0, 0, 0, vendorCases[202].address},
    {310, "DJI OSMO 2", "V203", 0, 0, 0, vendorCases[203].address},
    {311, "FIRETIDE 1", "V204", 0, 0, 0, vendorCases[204].address},
    {312, "TEAL DRONES 1", "V205", 0, 0, 0, vendorCases[205].address},
    {313, "FLOCK WI-FI WHOLE", "", 0, 0, 0, flockAsksWhole, nullptr, 1},
    {314, "FLOCK WI-FI HALF", "", 0, 0, 0, flockAsksHalf, nullptr, 2},
    {315, "DRONE NUMBER", "", 0xFFFA, 0, 0, nullptr, droneBasic},
    {316, "DRONE PLACE", "", 0xFFFA, 0, 0, nullptr, dronePlace},
    {317, "DRONE PILOT", "", 0xFFFA, 0, 0, nullptr, dronePilot},
    {318, "DRONE OPERATOR", "", 0xFFFA, 0, 0, nullptr, droneOperator},
    // From the air (Lookout src/air_alerts.h): the handheld's own address, then the raw frames carry the rest.
    {319, "PWNAGOTCHI", "", 0, 0, 0, pwnagotchiSta, nullptr, 0, RawKind::Pwnagotchi},
    {320, "EVIL TWIN",   "", 0, 0, 0, twinSta,       nullptr, 0, RawKind::EvilTwin},
    // Lookout's list after 0.11.2.
    {321, "AXON 2", "V206", 0, 0, 0, vendorCases[206].address},
    {322, "ADAPTIVE RECOG 1", "V207", 0, 0, 0, vendorCases[207].address},
    {323, "SHIELD AI 1", "V208", 0, 0, 0, vendorCases[208].address},
    // A fleet's dash camera: the word, a hyphen and four digits. Lookout marks the row and raises nothing.
    {324, "NAME FLEET DASH", "Dash-0427", 0, 0, 0, nameCases[12]},
    // What Lookout listed between 0.9 and 0.11: a hobby mesh radio, a dealer's car alarm, a tag, camera glasses by
    // maker and service together, a truck's camera, three hidden cameras by name, and more makers' addresses.
    {325, "MESHCORE", "MeshCore-0427", 0},
    {326, "KARR QT", "QT 4K7M2P9X", 0},
    {327, "KARR DR", "DR 8N3W5T1C", 0},
    {328, "SMARTTAG FD59", "TAG FD59", 0xFD59},
    {329, "GLASSES 01AB", "GLASSES CD", 0xFD5F, 0x01AB},
    {330, "MOTIVE 036E", "FLEET 036E", 0x0000, 0x036E},
    {331, "MOTIVE FC70", "FLEET FC70", 0xFC70},
    {332, "MOTIVE FC6D", "FLEET FC6D", 0xFC6D},
    {333, "NAME SPY GHBB", "GHBB-000000-ABCDE", 0, 0, 0, nameCases[13]},
    {334, "NAME SPY FHBB", "FHBB-000000-ABCDE", 0, 0, 0, nameCases[14]},
    {335, "NAME SPY BHCC", "BHCC-000000-ABCDE", 0, 0, 0, nameCases[15]},
    {336, "YUNEEC 1", "V209", 0, 0, 0, vendorCases[209].address},
    {337, "WABTEC 1", "V210", 0, 0, 0, vendorCases[210].address},
    {338, "ICOMERA 1", "V211", 0, 0, 0, vendorCases[211].address},
    {339, "ICOMERA 2", "V212", 0, 0, 0, vendorCases[212].address},
    {340, "UNION PACIFIC 1", "V213", 0, 0, 0, vendorCases[213].address},
    {341, "PHYSIO-CONTROL 1", "V214", 0, 0, 0, vendorCases[214].address},
    {342, "TATTILE 1", "V215", 0, 0, 0, vendorCases[215].address},
    {343, "TATTILE 2", "V216", 0, 0, 0, vendorCases[216].address},
    {344, "TATTILE 3", "V217", 0, 0, 0, vendorCases[217].address},
    {345, "TATTILE 4", "V218", 0, 0, 0, vendorCases[218].address},
    {346, "TATTILE 5", "V219", 0, 0, 0, vendorCases[219].address},
    {347, "TATTILE 6", "V220", 0, 0, 0, vendorCases[220].address},
    {348, "TATTILE 7", "V221", 0, 0, 0, vendorCases[221].address},
    {349, "TATTILE 8", "V222", 0, 0, 0, vendorCases[222].address},
    {350, "TATTILE 9", "V223", 0, 0, 0, vendorCases[223].address},
    {351, "TATTILE 10", "V224", 0, 0, 0, vendorCases[224].address},
    {352, "TATTILE 11", "V225", 0, 0, 0, vendorCases[225].address},
    {353, "TATTILE 12", "V226", 0, 0, 0, vendorCases[226].address},
    {354, "TATTILE 13", "V227", 0, 0, 0, vendorCases[227].address},
    {355, "TATTILE 14", "V228", 0, 0, 0, vendorCases[228].address},
    {356, "TATTILE 15", "V229", 0, 0, 0, vendorCases[229].address},
    {357, "TATTILE 16", "V230", 0, 0, 0, vendorCases[230].address},
    {358, "TATTILE 17", "V231", 0, 0, 0, vendorCases[231].address},
    {359, "TATTILE 18", "V232", 0, 0, 0, vendorCases[232].address},
    {360, "TATTILE 19", "V233", 0, 0, 0, vendorCases[233].address},
    {361, "TATTILE 20", "V234", 0, 0, 0, vendorCases[234].address},
    {362, "TATTILE 21", "V235", 0, 0, 0, vendorCases[235].address},
    {363, "TATTILE 22", "V236", 0, 0, 0, vendorCases[236].address},
    {364, "TATTILE 23", "V237", 0, 0, 0, vendorCases[237].address},
    {365, "TATTILE 24", "V238", 0, 0, 0, vendorCases[238].address},
    {366, "TATTILE 25", "V239", 0, 0, 0, vendorCases[239].address},
    {367, "TATTILE 26", "V240", 0, 0, 0, vendorCases[240].address},
    {368, "TATTILE 27", "V241", 0, 0, 0, vendorCases[241].address},
    {369, "TATTILE 28", "V242", 0, 0, 0, vendorCases[242].address},
    {370, "TATTILE 29", "V243", 0, 0, 0, vendorCases[243].address},
    {371, "TATTILE 30", "V244", 0, 0, 0, vendorCases[244].address},
    {372, "TATTILE 31", "V245", 0, 0, 0, vendorCases[245].address},
    {373, "TATTILE 32", "V246", 0, 0, 0, vendorCases[246].address},
    {374, "TATTILE 33", "V247", 0, 0, 0, vendorCases[247].address},
    {375, "TATTILE 34", "V248", 0, 0, 0, vendorCases[248].address},
    {376, "TATTILE 35", "V249", 0, 0, 0, vendorCases[249].address},
    {377, "TATTILE 36", "V250", 0, 0, 0, vendorCases[250].address},
    {378, "TATTILE 37", "V251", 0, 0, 0, vendorCases[251].address},
    {379, "TATTILE 38", "V252", 0, 0, 0, vendorCases[252].address},
    {380, "TATTILE 39", "V253", 0, 0, 0, vendorCases[253].address},
    {381, "TATTILE 40", "V254", 0, 0, 0, vendorCases[254].address},
    {382, "TATTILE 41", "V255", 0, 0, 0, vendorCases[255].address},
    {383, "TATTILE 42", "V256", 0, 0, 0, vendorCases[256].address},
    {384, "TATTILE 43", "V257", 0, 0, 0, vendorCases[257].address},
    {385, "TATTILE 44", "V258", 0, 0, 0, vendorCases[258].address},
    {386, "TATTILE 45", "V259", 0, 0, 0, vendorCases[259].address},
    {387, "TATTILE 46", "V260", 0, 0, 0, vendorCases[260].address},
    {388, "TATTILE 47", "V261", 0, 0, 0, vendorCases[261].address},
    {389, "TATTILE 48", "V262", 0, 0, 0, vendorCases[262].address},
};
inline constexpr std::size_t profileCount = sizeof profiles / sizeof profiles[0];

struct ProfileFamily {
    const char* label;
    std::array<unsigned, 32> ids;  // A run records at most 32 variants.
    unsigned count;
};
inline constexpr ProfileFamily families[] = {
    {"UTILITY INC", {40, 41}, 2},
    {"FLIPPER", {1, 18, 21, 22, 289, 290}, 6},
    {"TILE", {3, 4, 5}, 3},
    {"AXON", {9, 10, 11, 12, 13}, 5},
    {"TRACKER", {24, 25, 26, 27}, 4},
    // By what Lookout makes of them: a medium alert, a marked row, and the two together, a high alert.
    {"GLASSES", {31, 32, 33, 292, 293}, 5},
    {"MAYBE GLASSES", {29, 30, 294}, 3},
    {"CAM GLASSES", {291, 329}, 2},
    {"APPLE TAGS", {285, 286, 287}, 3},    // FIND MY (2) stays alone: one identity for a run of 12 minutes.
    {"APPLE DEVICE", {288}, 1},
    {"FLOCK BATTERY", {281, 282, 283}, 3},
    {"FLOCK SERIAL", {284}, 1},
    {"PIGVISION", {308}, 1},
    {"FLOCK WI-FI", {313, 314}, 2},
    {"DRONE ID", {28, 315, 316, 317, 318}, 5},
    {"PWNAGOTCHI", {319}, 1},
    {"EVIL TWIN", {320}, 1},
    {"DJI BLE", {302}, 1},
    {"TWO-WAY RADIO", {299, 300, 301}, 3},
    {"CAMERA BLE", {303, 304, 305, 306}, 4},
    {"RECORDER", {307}, 1},
    {"FLIPPER WI-FI", {309}, 1},
    {"GUNSHOT SENSOR", {34, 35, 36, 37, 38}, 5},
    {"WATCHGUARD VID", {44}, 1},
    {"DIGITAL ALLY", {45}, 1},
    {"DIGITAL BARR", {46}, 1},
    {"AXON", {47}, 1},
    {"AXON BLOCK 2", {321}, 1},   // A pad of its own: the shielded bench holds the AXON pad to its one case.
    {"CRADLEPOINT", {48, 50}, 2},
    {"REDFLEX", {49}, 1},
    {"FEDERAL SIGNAL", {51}, 1},
    {"STALKER RADAR", {52}, 1},
    {"SAMSARA", {53, 62, 65}, 3},
    {"L3 MOBILEVIS", {54}, 1},
    {"ZEPCAM", {55}, 1},
    {"KUSTOM SIGNALS", {56}, 1},
    {"DECATUR ELEC", {57}, 1},
    {"ELSAG", {58}, 1},
    {"ADAPTIVE RECOG", {322}, 1},
    {"MESHCORE", {325}, 1},
    {"KARR ALARM", {326, 327}, 2},
    {"SMARTTAG", {6, 328}, 2},
    {"MOTIVE", {330, 331, 332}, 3},
    {"SPY CAMERA", {333, 334, 335}, 3},
    {"TRAIN GEAR", {337, 338, 339, 340}, 4},
    {"PHYSIO-CONTROL", {341}, 1},
    {"TATTILE 1-24", {342, 343, 344, 345, 346, 347, 348, 349, 350, 351, 352, 353, 354, 355, 356, 357, 358, 359, 360, 361, 362, 363, 364, 365}, 24},
    {"TATTILE 25-48", {366, 367, 368, 369, 370, 371, 372, 373, 374, 375, 376, 377, 378, 379, 380, 381, 382, 383, 384, 385, 386, 387, 388, 389}, 24},
    {"PERCEPTICS", {59}, 1},
    {"PRO-VISION", {60}, 1},
    {"FLOCK SAFETY", {61}, 1},
    {"SHOTSPOTTER", {63}, 1},
    {"VIEVU", {64}, 1},
    {"HARRIS", {66, 69, 79}, 3},
    {"JENOPTIK", {67, 105}, 2},
    {"MOTOROLA SOL", {68, 80, 83, 99, 106, 125, 127}, 7},
    {"EADS TELECOM", {70}, 1},
    {"GENETEC", {71, 90, 93, 98}, 4},  // 126 (A414F2) is a control: Lookout no longer lists it.
    {"KENWOOD", {72}, 1},
    {"TAIT", {73}, 1},
    {"TEAM SIMOCO", {74}, 1},
    {"CODAN", {75}, 1},
    {"CODAN RADIO", {76}, 1},
    {"SELEX COMMS", {77}, 1},
    {"NEOLOGY", {78}, 1},
    {"SIMOCO", {81}, 1},
    {"SEPURA", {82}, 1},
    {"HAVIS", {84}, 1},
    {"SAFETY VISION", {85, 132}, 2},
    {"AIRBUS D&S", {86}, 1},
    {"IN MOTION TECH", {87}, 1},
    {"THALES", {88}, 1},
    {"ELSAG DATAMAT", {89}, 1},
    {"ICOM", {91}, 1},
    {"SIERRA WIRELES", {92, 100, 107, 114, 120, 129}, 6},
    {"KAPSCH", {94}, 1},
    {"DJI", {95, 97, 102, 104, 111, 112, 121, 122, 133}, 9},
    {"EKIN", {96}, 1},
    {"LYTX", {101, 108, 110, 119}, 4},
    {"SKYDIO", {103}, 1},
    {"VERTEX STD LMR", {109}, 1},
    {"HYTERA", {113, 124}, 2},
    {"GAMBER-JOHNSON", {115}, 1},
    {"AVIGILON ALTA", {116}, 1},
    {"SELEX ES", {117, 118}, 2},
    {"UBICQUIA", {123}, 1},
    {"KYMETA", {128}, 1},
    {"VERKADA", {130}, 1},
    {"JVC KENWOOD", {131}, 1},
    {"ROSCO VISION", {134}, 1},
    {"KIIROO NAMES", {274, 275}, 2},   // 276 (Launch) is a control: Lookout no longer lists it.
    {"BLE SERIAL", {277, 278}, 2},
    {"FIND HUB", {279, 280}, 2},
    {"ACTION CAM", {258, 259, 260, 261, 262, 295, 296, 297, 298}, 9},
    {"ACTION CAM", {135, 136, 137, 138, 139, 140, 141, 142, 143, 144, 257, 310}, 12},
    {"DASH CAM", {145, 146, 147, 148, 149, 150, 151, 152, 246, 247, 248, 249, 250, 251, 252, 253, 254, 255, 256, 324}, 20},
    {"IP CAM A-H", {153, 154, 155, 156, 157, 158, 159, 160, 161, 162, 163, 164, 165, 166, 167, 168, 169, 170, 171, 172, 173, 174, 175, 176, 311}, 25},
    {"IP CAM H-R", {177, 178, 179, 180, 181, 182, 183, 184, 185, 186, 187, 188, 189, 190, 191, 192, 193, 194, 195, 196, 197, 198, 199}, 23},
    {"IP CAM S-Z", {200, 201, 202, 203, 204, 205, 206, 207, 208, 209, 210, 211, 212, 213, 214, 215, 216, 217, 218, 219, 220, 221}, 22},
    {"DRONE MAKERS", {222, 223, 224, 225, 226, 227, 228, 229, 230, 231, 232, 312, 323, 336}, 14},
    {"L-3 BODY CAM", {244, 245}, 2},
    {"VEHICLE ROUTER", {233, 234, 235, 236, 237, 238, 239, 240, 241, 242, 243}, 11},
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
// A family pad's variant by its place in the family, and the place of a profile in the pad's family.
inline std::size_t familyVariant(std::size_t index, unsigned position) {
    const auto* family = familyFor(index);
    return family ? family->ids[position % family->count] - 1 : index;
}
inline unsigned variantPosition(std::size_t index, std::size_t profile) {
    const auto* family = familyFor(index);
    for (unsigned i = 0; family && i < family->count; ++i)
        if (family->ids[i] == profiles[profile].id) return i;
    return 0;
}
// Slow timing applies to a Wi-Fi family pad with more than one variant.
inline unsigned slowVariants(std::size_t index) {
    const auto* family = familyFor(index);
    return family && family->count > 1 && profiles[index].wifiAddress ? family->count : 0;
}

// Static random address, in NimBLE byte order. Each fixture gets its own
// identity so observations of one profile cannot age another profile's row.
inline std::array<uint8_t, 6> fixtureAddress(const Profile& profile) {
    // Pads past 254 carry the high bits in the second byte, so no two fixtures share an address.
    // The messages of the one made-up drone come from one address, as a drone's do.
    const unsigned id = profile.raw ? 315 : profile.id;
    return {static_cast<uint8_t>(id + 1), static_cast<uint8_t>(0x20 | ((id + 1) >> 8)), 0, 0, 0, 0xC2};
}

struct Advertisement {
    char bytes[31]{};
    std::size_t size = 0;
};

inline Advertisement advertisement(const Profile& profile) {
    Advertisement data;
    if (profile.raw) {
        data.size = sizeof data.bytes;
        std::memcpy(data.bytes, profile.raw, data.size);
        return data;
    }
    // What Apple's message says the thing is: two bits of the byte after 0x12, 0x19.
    const bool apple = profile.company == 0x004C && profile.makerData >= 0x1280 && profile.makerData <= 0x1283;
    const auto append = [&](uint8_t byte) { data.bytes[data.size++] = static_cast<char>(byte); };
    const auto nameLength = std::strlen(profile.name);
    const int evidenceSize = !profile.company && profile.service && profile.makerData ? 5
                           : profile.makerData ? 6 + apple
                           : (profile.company ? 4 : 0) + (profile.service ? 4 : 0);
    if (3 + 2 + nameLength + evidenceSize > sizeof data.bytes) return data;

    append(2); append(0x01); append(0x06);
    append(static_cast<uint8_t>(nameLength + 1)); append(0x09);
    for (const char* c = profile.name; *c; ++c) append(static_cast<uint8_t>(*c));

    if (profile.company) {
        // The company ID is little-endian. Lookout reads the marker in
        // wire order (0x12, 0x19). This fixture ends immediately after it.
        append(profile.makerData ? 5 + apple : 3); append(0xFF);
        append(profile.company & 0xFF); append(profile.company >> 8);
        if (profile.makerData) {
            append(profile.makerData >> 8); append(apple ? 0x19 : profile.makerData & 0xFF);
            if (apple) append(static_cast<uint8_t>((profile.makerData & 3) << 4));
        }
        if (profile.service) {          // Both: the maker's number and a service.
            append(3); append(0x03);
            append(profile.service & 0xFF); append(profile.service >> 8);
        }
    } else if (profile.service && profile.makerData) {
        // Service data: the service number, then the one byte its data begins with.
        append(4); append(0x16);
        append(profile.service & 0xFF); append(profile.service >> 8);
        append(profile.makerData >> 8);
    } else if (profile.service) {
        append(3); append(0x03);
        append(profile.service & 0xFF); append(profile.service >> 8);
    }
    return data;
}

// A device asking for any network, from the profile's address. The fields of a Flock camera's request and their
// order are facts published by others (Lookout's src/flock_probe.h says whom); the bytes here are ours. `half`
// leaves the order out: the same block asks, as a laptop with the same module would.
struct Asking {
    uint8_t bytes[96]{};
    std::size_t size = 0;
};
inline Asking asking(const Profile& profile) {
    Asking frame;
    const auto add = [&](std::initializer_list<uint8_t> more) { for (uint8_t b : more) frame.bytes[frame.size++] = b; };
    const auto blank = [&](uint8_t field, uint8_t size) { add({field, size}); frame.size += size; };
    add({0x40, 0, 0, 0, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF});
    for (int i = 0; i < 6; ++i) frame.bytes[frame.size++] = profile.wifiAddress[i];
    add({0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0, 0});
    add({0, 0});                                                        // No name: any network.
    add({1, 8, 0x82, 0x84, 0x8B, 0x96, 0x0C, 0x12, 0x18, 0x24});
    if (profile.asks != 1) return frame;
    add({221, 7, 0x50, 0x6F, 0x9A, 0x16, 0x03, 0x01, 0x03});
    blank(45, 26);
    blank(191, 12);
    add({221, 7, 0x00, 0x50, 0xF2, 0x08, 0, 0, 0});
    return frame;
}

// The raw frames of the three from-the-air pads. Each frame is as the radio sends it, without the four check
// bytes the hardware adds. Lookout reads a Pwnagotchi and a thrown-off flood from the frame itself, and the
// open twin from an open and a locked network of one name, by two makers, that stay half a minute.
struct RawFrames {
    uint8_t bytes[2][128]{};
    uint8_t size[2]{};
    uint8_t count = 0;
};
inline RawFrames air_raw(const Profile& profile) {
    RawFrames out;
    uint8_t* f = nullptr; std::size_t n = 0;
    const auto put = [&](std::initializer_list<uint8_t> more) { for (uint8_t b : more) f[n++] = b; };
    const auto mac = [&](const uint8_t a[6]) { for (int i = 0; i < 6; ++i) f[n++] = a[i]; };
    const auto beacon = [&](const uint8_t bssid[6], bool locked, const char* name) {
        put({0x80, 0, 0, 0}); mac(broadcast); mac(bssid); mac(bssid); put({0, 0});   // Beacon; broadcast; the sender; its network.
        put({0,0,0,0,0,0,0,0});                                                       // Timestamp.
        put({0x64, 0});                                                               // Beacon interval, 100.
        put({uint8_t(locked ? 0x11 : 0x01), 0});                                      // Capability: a network, encrypted or not.
        const uint8_t len = uint8_t(std::strlen(name)); put({0, len});                // The name.
        for (uint8_t i = 0; i < len; ++i) f[n++] = uint8_t(name[i]);
        put({1, 1, 0x82});                                                            // One supported rate.
        put({3, 1, 1});                                                               // Channel 1.
        if (locked)                                                                   // RSN: WPA2 with CCMP and a pre-shared key.
            put({48, 20, 1, 0, 0,0x0F,0xAC,4, 1,0, 0,0x0F,0xAC,4, 1,0, 0,0x0F,0xAC,2, 0,0});
    };
    switch (profile.rawKind) {
    case RawKind::Pwnagotchi:                                                         // A beacon signed by the one sender, no name.
        f = out.bytes[0]; n = 0;
        put({0x80, 0, 0, 0}); mac(broadcast); mac(pwnagotchiSigner); mac(pwnagotchiSigner); put({0, 0});
        put({0,0,0,0,0,0,0,0}); put({0x64, 0}); put({0, 0}); put({0, 0}); put({1, 1, 0x82});
        out.size[0] = uint8_t(n); out.count = 1; break;
    case RawKind::EvilTwin:                                                           // One name, open and locked, from two addresses.
        f = out.bytes[0]; n = 0; beacon(twinOpenBssid, false, twinName); out.size[0] = uint8_t(n);
        f = out.bytes[1]; n = 0; beacon(twinLockBssid, true,  twinName); out.size[1] = uint8_t(n);
        out.count = 2; break;
    default: break;
    }
    return out;
}

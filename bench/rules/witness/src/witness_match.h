// The witness's judgement, apart from the radio so the desk tests can run it: which case a
// frame came from, and whether it meets that case's rule as RULES.csv states it.
#pragma once
#include <cctype>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include "cases.h"

namespace witness {
inline bool begins(const uint8_t* address, const uint8_t* prefix, unsigned bits) {
    const unsigned whole = bits / 8, rest = bits % 8;
    if (memcmp(address, prefix, whole)) return false;
    return !rest || !((address[whole] ^ prefix[whole]) & uint8_t(0xFF << (8 - rest)));
}
inline bool startsFolded(const uint8_t* text, unsigned length, const char* start) {
    const unsigned want = strlen(start);
    if (length < want) return false;
    for (unsigned i = 0; i < want; ++i)
        if (tolower(text[i]) != tolower(static_cast<unsigned char>(start[i]))) return false;
    return true;
}

// A beacon (the whole 802.11 frame, its name the first element): the case it came from, or
// -1, and whether it meets the rule.
inline int beacon(const uint8_t* f, unsigned size, bool& ok) {
    if (size < 38 + 4 || f[0] != 0x80 || f[36] != 0) return -1;
    const unsigned length = f[37];
    if (length > 32 || size < 38 + length + 4) return -1;
    const uint8_t* ssid = f + 38;
    for (const auto& c : wifiCases) {
        if (memcmp(f + 16, c.bssid, 6) || memcmp(f + 10, c.bssid, 6)) continue;
        ok = length == strlen(c.ssid) && !memcmp(ssid, c.ssid, length) &&
             (!c.bits || begins(f + 16, c.prefix, c.bits)) &&
             (!c.nameStarts || startsFolded(ssid, length, c.nameStarts));
        return c.number;
    }
    return -1;
}

// What Lookout reads from an advertisement: name, maker number and the two bytes after it,
// a 16-bit service, and with no maker number the first byte of that service's data.
struct Advert {
    char name[32] = {};
    int32_t company = -1, maker = -1;
    uint16_t service = 0;
};
inline Advert parse(const uint8_t* p, size_t size) {
    Advert a;
    int32_t dataFirst = -1;
    for (size_t at = 0; at + 1 < size;) {
        const unsigned length = p[at];
        if (!length || at + 1 + length > size) break;
        const uint8_t type = p[at + 1];
        const uint8_t* v = p + at + 2;
        const unsigned n = length - 1;
        if ((type == 0x08 || type == 0x09) && n < sizeof a.name) { memcpy(a.name, v, n); a.name[n] = 0; }
        else if (type == 0xFF && n >= 2) {
            a.company = v[0] | v[1] << 8;
            if (n >= 4) a.maker = v[2] << 8 | v[3];
            // Apple's message of a thing away from its owner: what kind, as Skateboard's bleMakerData keeps it.
            if (n >= 5 && a.company == 0x004C && a.maker == 0x1219) a.maker = 0x1280 | (v[4] >> 4 & 3);
        } else if ((type == 0x02 || type == 0x03) && n >= 2 && !a.service) a.service = v[0] | v[1] << 8;
        else if (type == 0x16 && n >= 2) {
            a.service = v[0] | v[1] << 8;
            if (n >= 3) dataFirst = v[2];
        }
        at += 1 + length;
    }
    if (a.company < 0 && dataFirst >= 0) a.maker = dataFirst << 8 | 0xFF;
    return a;
}

// An advertisement from `address` (most significant byte first): the case, or -1, and
// whether it meets the rule.
inline int advertisement(const uint8_t* address, const uint8_t* data, size_t size, bool& ok) {
    for (const auto& c : bleCases) {
        if (memcmp(address, c.address, 6)) continue;
        const Advert a = parse(data, size);
        ok = (c.company < 0 || c.company == a.company) &&
             (!c.nameStarts || !strncmp(a.name, c.nameStarts, strlen(c.nameStarts))) &&
             (!c.service || c.service == a.service) &&
             (c.maker < 0 || c.maker == a.maker);
        return c.number;
    }
    return -1;
}

// Wi-Fi channels the witness can listen on: 2.4 GHz 1 to 13, and the 5 GHz 20 MHz channels.
inline bool listenChannel(unsigned c) {
    return (c >= 1 && c <= 13) || (c >= 36 && c <= 144 && c % 4 == 0) || (c >= 149 && c <= 177 && c % 4 == 1);
}

// The USB input, one byte at a time: '?' asks for the counts at once (no newline); "C<channel>"
// and a newline asks to listen on that channel. feed() returns '?' for a question, 'C' for a
// whole channel line with `channel` set (0 when the line was not a number), else 0.
struct Input {
    bool inLine = false;
    unsigned value = 0, digits = 0;
    char feed(int c, unsigned& channel) {
        if (c == '?' && !inLine) return '?';
        if (c == 'C' && !inLine) { inLine = true; value = digits = 0; return 0; }
        if (!inLine) return 0;
        if (c == '\n' || c == '\r') {
            inLine = false;
            channel = digits && digits <= 3 ? value : 0;
            return 'C';
        }
        if (c >= '0' && c <= '9') { value = value * 10 + unsigned(c - '0'); ++digits; }
        else digits = 4;                       // Anything else spoils the line.
        return 0;
    }
};
}

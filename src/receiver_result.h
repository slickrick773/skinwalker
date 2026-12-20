#pragma once
#include <cstdint>
#include <cstring>

// Numeric USB receipt for the most recently completed run. No radio commands.
struct ReceiverResult {
    uint32_t run;
    unsigned heard, severity;  // heard: 0 unknown, 1 heard, 2 observed absent
                               // severity: 0 unknown, 1 LOW, 2 MEDIUM, 3 HIGH
    unsigned variantsHeard = 0, variantsExpected = 0;
    // With the counts, optionally: how many heard variants the receiver classified as expected,
    // and how many an independent witness heard. -1: not reported.
    int matched = -1, witness = -1;
    static bool number(const char*& p, uint32_t& value) {
        value = 0;
        if (*p < '0' || *p > '9') return false;
        do {
            unsigned digit = *p++ - '0';
            if (value > (UINT32_MAX - digit) / 10) return false;
            value = value * 10 + digit;
        } while (*p >= '0' && *p <= '9');
        return true;
    }
    static bool parse(const char* p, ReceiverResult& result) {
        if (std::strncmp(p, "RESULT,", 7)) return false;
        p += 7;
        uint32_t token, observed, level;
        if (!number(p,token) || !token || *p++ != ',' || !number(p,observed) ||
            *p++ != ',' || !number(p,level) || observed > 2 || level > 3 ||
            (level && observed != 1)) return false;
        uint32_t count = 0, total = 0;
        if (*p) {
            if (*p++ != ',' || !number(p,count) || *p++ != ',' || !number(p,total) ||
                !total || total > 255 || count > total ||
                observed != (count ? 1u : 2u)) return false;
        }
        // RESULT,run,heard,tier,count,total[,matched[,witness]]: either may be left empty.
        int matched = -1, witness = -1;
        if (total && *p == ',') {
            ++p;
            uint32_t value;
            if (*p && *p != ',') {
                if (!number(p,value) || value > count) return false;
                matched = static_cast<int>(value);
            }
            if (*p == ',') {
                ++p;
                if (*p) {
                    if (!number(p,value) || value > total) return false;
                    witness = static_cast<int>(value);
                }
            }
        }
        if (*p) return false;
        result = {token, observed, level, count, total};
        result.matched = matched;
        result.witness = witness;
        return true;
    }
};

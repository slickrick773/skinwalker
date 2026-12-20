#pragma once
#include "wire.h"
#include <mbedtls/md.h>

namespace nodekit {
// The tag: the first tagBytes of HMAC-SHA256 under the key, over every byte before the tag.
inline bool tagOf(const Message& m, const uint8_t key[keyBytes], uint8_t out[tagBytes]) {
    const auto* info = mbedtls_md_info_from_type(MBEDTLS_MD_SHA256);
    uint8_t mac[32];
    if (!info || mbedtls_md_hmac(info, key, keyBytes, reinterpret_cast<const uint8_t*>(&m),
                                 offsetof(Message, tag), mac)) return false;
    memcpy(out, mac, tagBytes);
    return true;
}
// Stamp a frame with the sender's next count and its tag. False with no count or no key.
inline bool seal(Message& m, const uint8_t key[keyBytes], uint32_t count) {
    if (!count || blank(key, keyBytes) || m.kind == Kind::Add) return false;
    m.count = count;
    return tagOf(m, key, m.tag);
}
// A frame carrying a count and the tag this key gives it. Compared in full, not stopping early.
inline bool sealed(const Message& m, const uint8_t key[keyBytes]) {
    uint8_t expected[tagBytes];
    if (!m.count || m.kind == Kind::Add || blank(key, keyBytes) || !tagOf(m, key, expected)) return false;
    uint8_t diff = 0;
    for (unsigned i = 0; i < tagBytes; ++i) diff |= expected[i] ^ m.tag[i];
    return !diff;
}
// A sender's count only rises, across restarts too: before a block of counts is used, the top
// of the block is kept (in flash, by the caller's keep), and a restart begins from that top.
struct Counter {
    static constexpr uint32_t block = 0x10000;
    uint32_t next = 0, limit = 0;
    void begin(uint32_t kept) { next = limit = kept; }
    // The next count, or 0 if the next block could not be kept (or the counts are spent).
    template <class Keep> uint32_t take(Keep keep) {
        if (next >= limit) {
            if (limit > UINT32_MAX - block || !keep(limit + block)) return 0;
            limit += block;
        }
        return ++next;
    }
};
}

// The node link's tag and count (nodes/seal.h), on the desk stand-in for mbedtls.
#include "../nodes/seal.h"
#include <cassert>
#include <cstdio>
using namespace nodekit;

static bool hex(const uint8_t* bytes, const char* expected) {
    char text[65]{};
    for (unsigned i = 0; i < strlen(expected) / 2; ++i) snprintf(text + 2 * i, 3, "%02x", bytes[i]);
    return !strcmp(text, expected);
}

int main() {
    // The stand-in is HMAC-SHA256: RFC 4231 cases 1, 2 and 6 (a key longer than a block).
    uint8_t mac[32], key20[20], key131[131];
    const auto* sha = mbedtls_md_info_from_type(MBEDTLS_MD_SHA256);
    memset(key20, 0x0b, sizeof key20);
    assert(!mbedtls_md_hmac(sha, key20, 20, (const uint8_t*)"Hi There", 8, mac));
    assert(hex(mac, "b0344c61d8db38535ca8afceaf0bf12b881dc200c9833da726e9376c2e32cff7"));
    assert(!mbedtls_md_hmac(sha, (const uint8_t*)"Jefe", 4, (const uint8_t*)"what do ya want for nothing?", 28, mac));
    assert(hex(mac, "5bdcc146bf60754e6a042426089575c75a003f089d2739839dec58b964ec3843"));
    memset(key131, 0xaa, sizeof key131);
    const char* large = "Test Using Larger Than Block-Size Key - Hash Key First";
    assert(!mbedtls_md_hmac(sha, key131, 131, (const uint8_t*)large, strlen(large), mac));
    assert(hex(mac, "60e431591ee0b67f0d8a26aacbf5b77f8e0bc6213728c5140546040f0ee37f54"));

    // The byte layout, pinned: a Start sealed under key 01..10 with count 7 (Python's hmac agrees).
    uint8_t key[keyBytes], other[keyBytes];
    for (unsigned i = 0; i < keyBytes; ++i) { key[i] = uint8_t(i + 1); other[i] = uint8_t(i + 2); }
    Message m;
    m.kind = Kind::Start; m.network = 0x4F2A; m.run = 0x1234;
    m.idA[0] = 0xA1; m.idA[1] = 0xB2; m.idA[2] = 0xC3; m.idB[0] = 1; m.idB[1] = 2; m.idB[2] = 3;
    m.challengeA = 0x0102; m.challengeB = 0x0304;
    assert(valid(m) && !sealed(m, key));                            // untagged: refused
    assert(seal(m, key, 7) && sealed(m, key));
    assert(hex(reinterpret_cast<const uint8_t*>(&m), "5304022a4f0700000000003412a1b2c301020302010403a10dfede"));

    // Any byte changed, or another key, and the tag no longer holds.
    for (unsigned i = 0; i < sizeof m; ++i) {
        Message bent = m;
        reinterpret_cast<uint8_t*>(&bent)[i] ^= 0x01;
        assert(!sealed(bent, key));
    }
    assert(!sealed(m, other));
    Message moved = m; moved.network = 0x1111; assert(!sealed(moved, key));   // another network
    Message zeroed = m; memset(zeroed.tag, 0, tagBytes); assert(!sealed(zeroed, key));
    // No count, no key, or an Add: nothing is sealed.
    Message plain = m;
    assert(!seal(plain, key, 0));
    uint8_t none[keyBytes]{};
    assert(!seal(plain, none, 8) && !sealed(m, none));
    Handover h; h.network = 0x4F2A; h.id[2] = 1; memcpy(h.key, key, keyBytes);
    Message add = frame(h);
    assert(valid(add) && !seal(add, key, 9) && !sealed(add, key));
    // An Add must carry a network, a node and a key; the old version byte is refused.
    Handover empty = h; memset(empty.key, 0, keyBytes); assert(!valid(frame(empty)));
    Handover nobody = h; memset(nobody.id, 0, 3); assert(!valid(frame(nobody)));
    Message old = m; old.signature[1] = 3; assert(!valid(old));

    // A report from a node with no network is untagged: any count, tag or channel is refused.
    Message bare; bare.idA[2] = 5; bare.challengeA = 9;
    assert(valid(bare));
    Message tagged = bare; tagged.count = 1; assert(!valid(tagged));
    tagged = bare; tagged.tag[0] = 1; assert(!valid(tagged));
    tagged = bare; tagged.channel = 6; assert(!valid(tagged));

    // Counts only rise, across a restart too: a block is kept before it is used.
    uint32_t kept = 0, keeps = 0;
    auto keep = [&](uint32_t top) { kept = top; ++keeps; return true; };
    Counter c; c.begin(0);
    assert(c.take(keep) == 1 && kept == Counter::block && keeps == 1);
    for (uint32_t i = 2; i <= Counter::block; ++i) assert(c.take(keep) == i);
    assert(keeps == 1 && c.take(keep) == Counter::block + 1 && kept == 2 * Counter::block && keeps == 2);
    Counter restarted; restarted.begin(kept);
    assert(restarted.take(keep) == 2 * Counter::block + 1);         // above anything sent before
    Counter failing; failing.begin(0);
    assert(!failing.take([](uint32_t) { return false; }));          // unkept: no count at all
    Counter spent; spent.begin(UINT32_MAX - 1);
    assert(!spent.take(keep));
    std::puts("Node link tags: HMAC-SHA256 vectors, the pinned layout, every byte bent, another key or network, untagged frames, counts that only rise.");
}

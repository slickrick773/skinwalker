#pragma once
#include <cstddef>
#include <cstdint>
#include <cstring>

namespace nodekit {
enum class Kind : uint8_t { Report = 1, Start, Stop, Assign, Add };
enum class State : uint8_t { Idle, Running, Fault };
constexpr unsigned keyBytes = 16, tagBytes = 4;

// Fixed little-endian wire format shared by the ESP32-C5 endpoints. Version 4: a key.
// A handheld makes a network number and a 16-byte key once at random and keeps them. At ADD it
// hands both, in the clear, to a node that carries none (Add). Every other frame from a node
// that has them, and every Assign, Start and Stop, carries the sender's count, which only rises,
// and a tag: the first four bytes of HMAC-SHA256 under the key over every byte before the tag.
// A node with no network reports untagged: network, count and tag all zero.
//   Report  node to handheld: idA is the sender, challengeA its challenge, channel the one
//           it has been given (0: none yet). The B fields are zero.
//   Assign, Start, Stop  handheld to nodes: idA holds channel 6 and idB channel 9. Start and
//           Stop also carry the run and each node's last reported challenge.
//
//   byte  0  'S'          byte 11  run (2)
//   byte  1  4, version   byte 13  idA (3)
//   byte  2  kind         byte 16  idB (3)
//   byte  3  network (2)  byte 19  challengeA (2)
//   byte  5  count (4)    byte 21  challengeB (2)
//   byte  9  channel      byte 23  tag (4)
//   byte 10  state        27 bytes
struct __attribute__((packed)) Message {
    uint8_t signature[2] = {'S',4};
    Kind kind = Kind::Report;
    uint16_t network = 0;
    uint32_t count = 0;
    uint8_t channel = 0;
    State state = State::Idle;
    uint16_t run = 0;
    uint8_t idA[3] = {}, idB[3] = {};
    uint16_t challengeA = 0, challengeB = 0;
    uint8_t tag[tagBytes] = {};
    uint16_t challenge(unsigned ch) const { return ch == 6 ? challengeA : ch == 9 ? challengeB : 0; }
    const uint8_t* holder(unsigned ch) const { return ch == 9 ? idB : idA; }
    // The channel this message gives the node with that id: 6, 9 or 0.
    unsigned channelOf(const uint8_t id[3]) const {
        return !memcmp(idA, id, 3) ? 6 : !memcmp(idB, id, 3) ? 9 : 0;
    }
};
static_assert(sizeof(Message) == 27);   // With its four-byte field header, a whole advertisement.
static_assert(offsetof(Message, tag) == 23);

// Add, handheld to one node, only while its owner has adding open: the network and the key.
//   byte 0 'S', 1 version, 2 kind (Add), 3 network (2), 5 id (3), 8 key (16), 24 zero (3)
struct __attribute__((packed)) Handover {
    uint8_t signature[2] = {'S',4};
    Kind kind = Kind::Add;
    uint16_t network = 0;
    uint8_t id[3] = {};
    uint8_t key[keyBytes] = {};
    uint8_t spare[3] = {};
};
static_assert(sizeof(Handover) == sizeof(Message));
inline Handover handover(const Message& m) { Handover h; memcpy(&h, &m, sizeof h); return h; }
inline Message frame(const Handover& h) { Message m; memcpy(&m, &h, sizeof m); return m; }

inline bool named(const uint8_t id[3]) { return id[0] || id[1] || id[2]; }
inline bool blank(const uint8_t* bytes, unsigned n) { uint8_t any = 0; while (n--) any |= bytes[n]; return !any; }
// Shape only. Whether a tag is right is for whoever holds the key (seal.h).
inline bool valid(const Message& m) {
    if (m.signature[0] != 'S' || m.signature[1] != 4) return false;
    if (m.kind == Kind::Add) {
        const auto h = handover(m);
        return h.network && named(h.id) && !blank(h.key, keyBytes) && blank(h.spare, sizeof h.spare);
    }
    if (m.kind == Kind::Report)
        return (m.channel == 0 || m.channel == 6 || m.channel == 9) && named(m.idA) && m.challengeA &&
               !named(m.idB) && !m.challengeB && m.state <= State::Fault &&
               (m.state != State::Running || (m.run && m.channel)) &&
               // A node with no network has no key and no channel: nothing to tag.
               (m.network || (!m.count && !m.channel && blank(m.tag, tagBytes)));
    if (!m.network || m.channel || m.state != State::Idle || !memcmp(m.idA, m.idB, 3)) return false;
    if (m.kind == Kind::Assign)
        return !m.run && !m.challengeA && !m.challengeB && (named(m.idA) || named(m.idB));
    return (m.kind == Kind::Start || m.kind == Kind::Stop) && m.run && m.challengeA && m.challengeB &&
           named(m.idA) && named(m.idB);
}
// resendMs: a sender re-tags what it is saying at least this often, with a higher count, so
// its receiver takes only counts above the last and still hears it as fresh.
constexpr uint32_t staleMs = 4000, startMs = 6000, durationMs = 120000, addMs = 30000, resendMs = 1000;
}

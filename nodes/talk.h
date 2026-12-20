#pragma once
#include "group.h"
#include "seal.h"

namespace nodekit {
// What the handheld says to its nodes, and that it stops saying it. Apart from the radio (link.h)
// so the desk can run it against a stand-in (tests/node_talk_test.cpp).
//
// One rule above the rest: nothing stays on the air unless it is what is meant now. A message that
// cannot be made or sent takes the last one off the air with it, because the last one may be the
// hand-over, which carries the key in the clear (ADD closed and the
// hand-over went on being sent when the next message's count could not be kept).
template <class R> class Talk {
    R& radio;
    bool sent = false;
    Message last{};          // What was last said, before its count and tag.
    uint32_t sentAt = 0;
public:
    Group group;
    Counter counter;
    bool stuck = false;      // The radio would not stop sending when told to. Tried again every tick.
    explicit Talk(R& r) : radio(r) {}
    void fresh() { sent = false; }
    // Off the air. False if the radio would not stop: stuck then says so until it does.
    bool silence() { stuck = !radio.quiet(); sent = false; return !stuck; }
    // keep: saves the top of the next block of counts (seal.h, Counter).
    template <class Keep> void tick(uint32_t now, Keep keep) {
        group.tick(now);
        // Idle, the handheld hands its key to a node being added, else says who holds which
        // channel; in a run, the Start or Stop.
        Message say = group.command;
        Handover add;
        const bool idle = group.phase == Group::Idle;
        if (idle && group.offer(now, add)) say = frame(add);
        else if (idle && !group.assign(say)) { silence(); return; }
        // Said again, with a new count, at least every resendMs, so a node hears it as fresh.
        if (sent && !memcmp(&last, &say, sizeof say) && radio.transmitting() && now - sentAt < resendMs) return;
        Message out = say;
        bool ok = say.kind == Kind::Add || seal(out, group.key, counter.take(keep));
        if (ok) ok = radio.send(out);
        if (ok) { sent = true; last = say; sentAt = now; stuck = false; return; }
        silence();
        if (!idle) group.stop(now, true);
    }
};
}

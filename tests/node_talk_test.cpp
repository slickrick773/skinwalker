// What the handheld says to its nodes, against a radio that can be made to refuse (nodes/talk.h).
#include "../nodes/talk.h"
#include <cassert>
using namespace nodekit;
constexpr uint16_t net=0x4F2A;
static const uint8_t key[keyBytes]={9,8,7,6,5,4,3,2,1,1,2,3,4,5,6,7};
struct FakeRadio {
    bool on=false,refuseStop=false,refuseSend=false;Message air{};unsigned sends=0;
    bool quiet(){if(on && refuseStop)return false;on=false;return true;}
    bool send(const Message& m){if(!quiet() || refuseSend)return false;air=m;on=true;++sends;return true;}
    bool transmitting() const{return on;}
};
static bool keeps(uint32_t){return true;}
static bool keepsNothing(uint32_t){return false;}
// A node with no network yet, as it reports itself.
static Message stranger(uint8_t id){Message m;m.idA[2]=id;m.challengeA=5;assert(valid(m));return m;}
static bool carriesKey(const FakeRadio& r){return r.on && r.air.kind==Kind::Add;}

int main(){
    // ADD open, a new node near: the hand-over goes out. It carries the key.
    FakeRadio radio;Talk<FakeRadio> talk(radio);
    talk.group.network=net;memcpy(talk.group.key,key,keyBytes);talk.counter.begin(0);
    talk.group.openAdding(100);talk.group.hear(stranger(1),200);
    talk.tick(300,keeps);assert(carriesKey(radio) && !talk.stuck);
    // ADD runs out. What follows is who holds which channel, sealed: the hand-over is replaced.
    talk.tick(300+addMs,keeps);assert(radio.on && radio.air.kind==Kind::Assign && !carriesKey(radio));

    // ADD runs out and the next message's count cannot be kept. The hand-over
    // must not stay on the air for want of something to replace it.
    FakeRadio b;Talk<FakeRadio> second(b);
    second.group.network=net;memcpy(second.group.key,key,keyBytes);second.counter.begin(0);
    second.group.openAdding(100);second.group.hear(stranger(1),200);
    second.tick(300,keepsNothing);assert(carriesKey(b));              // the hand-over needs no count
    second.tick(300+addMs,keepsNothing);assert(!b.on && !second.stuck);
    second.tick(400+addMs,keeps);assert(b.on && b.air.kind==Kind::Assign);   // and it recovers when the count is kept

    // The radio refuses the replacement but will stop: silence, no fault.
    FakeRadio c;Talk<FakeRadio> third(c);
    third.group.network=net;memcpy(third.group.key,key,keyBytes);third.counter.begin(0);
    third.group.openAdding(100);third.group.hear(stranger(1),200);
    third.tick(300,keeps);assert(carriesKey(c));
    c.refuseSend=true;third.tick(300+addMs,keeps);assert(!c.on && !third.stuck);

    // The radio will not stop at all: a fault that stays until it does, tried again each tick.
    FakeRadio d;Talk<FakeRadio> fourth(d);
    fourth.group.network=net;memcpy(fourth.group.key,key,keyBytes);fourth.counter.begin(0);
    fourth.group.openAdding(100);fourth.group.hear(stranger(1),200);
    fourth.tick(300,keeps);assert(carriesKey(d));
    d.refuseStop=true;fourth.tick(300+addMs,keeps);assert(fourth.stuck && d.on);
    assert(!fourth.silence() && fourth.stuck);
    d.refuseStop=false;assert(fourth.silence() && !fourth.stuck && !d.on);

    // No node at all and nothing to say: nothing is left on the air.
    FakeRadio e;Talk<FakeRadio> fifth(e);
    fifth.group.network=net;memcpy(fifth.group.key,key,keyBytes);fifth.counter.begin(0);
    e.on=true;e.air.kind=Kind::Add;fifth.tick(10,keeps);assert(!e.on);
    return 0;
}

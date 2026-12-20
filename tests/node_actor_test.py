"""Exercise the XIAO command handler with an in-memory control link."""
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
actor = (root / 'bench/wifi/src/node_role.h').read_text().split('namespace {', 1)[1]
prefix = r'''
#include "group.h"
#include "kept.h"
#include <cassert>
static uint32_t clockMs, starts, stops;
static bool live=false, fault=false, ready=true;
static uint8_t windowChannel=0;
static uint32_t millis(){return clockMs;}
static bool nonceRepeats;      // The random source gives the last number once more.
static uint32_t nonce(){static uint32_t next=10;if(nonceRepeats){nonceRepeats=false;return next;}return ++next;}
static void nodeIdentity(uint8_t out[3]){out[0]=0xA1;out[1]=0xB2;out[2]=0xC3;}
static uint16_t kept; static uint8_t keptKey[16]; static uint32_t keptCount; static bool button;
static bool keptBroken;        // The kept record is there and cannot be read.
static nodekit::KeptState loadLink(uint16_t& n,uint8_t k[16]){
    if(keptBroken){n=0;memset(k,0,16);return nodekit::KeptState::Fault;}
    n=kept;memcpy(k,keptKey,16);return kept?nodekit::KeptState::Good:nodekit::KeptState::None;}
static bool saveLink(uint16_t n,const uint8_t* k){kept=n;if(k)memcpy(keptKey,k,16);else{memset(keptKey,0,16);keptBroken=false;}return true;}
static bool unreadable=false;
static bool loadCount(nodekit::Counter& c){if(unreadable)return false;c.begin(keptCount);return true;}
static bool countRefused;      // The storage will not keep the next block of counts.
static bool saveCount(uint32_t c){if(countRefused)return false;keptCount=c;return true;}
static bool forgetHeld(){return button;}
struct {int available(){return 0;} int read(){return 0;}
    void println(const char*){} void printf(const char*,unsigned,unsigned=0){} } Serial;
static bool hostUp=true;
namespace skateboard::platform::esp32c5 {bool beginBleHost(){return hostUp;}}
static bool stopRadio(){++stops;live=false;return true;}
static bool beginRole(char c){assert(c=='l' && windowChannel);++starts;live=true;return true;}
namespace nodekit {
struct Radio {
    Message incoming{}, outgoing{}; bool pending=false;
    bool listening=true;bool listen(){return listening;} void close(){}
    bool onAir=false, quietFails=false; unsigned quiets=0;
    bool transmitting(){return onAir;}
    bool quiet(){++quiets;if(quietFails)return false;onAir=false;return true;}
    bool send(Message m){if(!quiet())return false;outgoing=m;onAir=true;return true;}
    bool command(Message& m,uint32_t& at){
        if(!pending)return false;
        pending=false;m=incoming;at=clockMs;return true;
    }
};
}
namespace {
'''
suffix = r'''
int main(int argc,char**){
    const unsigned channel=argc>1?9:6;       // which channel the handheld gives this node
    const uint8_t other[3]={1,2,3};
    uint16_t net=0x4F2A;
    uint8_t handKey[keyBytes],wrongKey[keyBytes];
    for(unsigned i=0;i<keyBytes;++i){handKey[i]=uint8_t(i+1);wrongKey[i]=uint8_t(i+2);}
    const uint8_t* useKey=handKey;
    uint32_t count=0;                         // the handheld's count
    auto raw=[&](Message cmd){assert(valid(cmd));nodeRadio.incoming=cmd;nodeRadio.pending=true;nodeTick();};
    auto deliver=[&](Message cmd){assert(seal(cmd,useKey,++count));raw(cmd);};
    auto order=[&](Kind kind,uint16_t run,uint16_t challenge){
        Message m;m.kind=kind;m.run=run;m.network=net;
        memcpy(channel==6?m.idA:m.idB,nodeId,3);memcpy(channel==6?m.idB:m.idA,other,3);
        if(kind!=Kind::Assign){m.challengeA=m.challengeB=7;(channel==6?m.challengeA:m.challengeB)=challenge;}
        return m;
    };
    auto add=[&](uint16_t network,const uint8_t id[3],const uint8_t* key){
        Handover h;h.network=network;memcpy(h.id,id,3);memcpy(h.key,key,keyBytes);raw(frame(h));
    };
    nodeSetup();nodeTick();
    auto first=nodeRadio.outgoing;
    assert(valid(first) && first.channel==0 && first.state==State::Idle && !memcmp(first.idA,nodeId,3));
    assert(first.network==0 && first.count==0);                // untagged: it has no key to tag with
    // With no network it takes nothing: not a Start, not an Assign, not an Add for another node.
    deliver(order(Kind::Start,79,first.challengeA));
    assert(starts==0 && nodeRadio.outgoing.channel==0 && nodeRadio.outgoing.network==0);
    deliver(order(Kind::Assign,0,0));assert(kept==0 && nodeRadio.outgoing.channel==0);
    add(net,other,handKey);assert(kept==0);
    // The Add that names it gives it the network and the key, kept together; its reports are
    // tagged from then on, with counts that rise.
    add(net,nodeId,handKey);
    assert(kept==net && !memcmp(keptKey,handKey,keyBytes) && nodeRadio.outgoing.network==net);
    assert(sealed(nodeRadio.outgoing,handKey) && !sealed(nodeRadio.outgoing,wrongKey));
    const auto said=nodeRadio.outgoing.count;
    clockMs+=resendMs;nodeTick();assert(nodeRadio.outgoing.count>said && sealed(nodeRadio.outgoing,handKey));
    deliver(order(Kind::Assign,0,0));assert(nodeRadio.outgoing.channel==channel);
    // A second Add, whoever sends it, changes nothing.
    add(0x1111,nodeId,wrongKey);assert(kept==net && !memcmp(keptKey,handKey,keyBytes));
    // Another handheld's orders are nothing to it now, whatever they name.
    net=0x1111;clockMs+=staleMs;nodeTick();assert(nodeRadio.outgoing.channel==0);
    deliver(order(Kind::Assign,0,0));deliver(order(Kind::Start,81,first.challengeA));
    assert(starts==0 && kept==0x4F2A && nodeRadio.outgoing.channel==0);
    net=0x4F2A;
    // Of its own network, a frame untagged or tagged under another key is refused.
    raw(order(Kind::Assign,0,0));assert(nodeRadio.outgoing.channel==0);
    useKey=wrongKey;deliver(order(Kind::Assign,0,0));assert(nodeRadio.outgoing.channel==0);
    useKey=handKey;
    // A Start is refused by a node that holds no channel yet, though it takes the channel.
    deliver(order(Kind::Start,80,first.challengeA));
    assert(starts==0 && !live && nodeRadio.outgoing.channel==channel);
    // An Assign that names two other nodes gives it nothing.
    Message elsewhere;elsewhere.kind=Kind::Assign;elsewhere.network=net;elsewhere.idA[0]=9;elsewhere.idB[0]=8;
    deliver(elsewhere);assert(nodeRadio.outgoing.channel==channel);
    auto m=order(Kind::Start,88,first.challengeA);
    deliver(m);deliver(m);
    assert(starts==1 && live && nodeRadio.outgoing.state==State::Running);
    // Running, it keeps its channel whoever the handheld names, and a wrong-run stop is ignored.
    auto swapped=m;memcpy(swapped.idA,m.idB,3);memcpy(swapped.idB,m.idA,3);deliver(swapped);
    assert(live && nodeRadio.outgoing.channel==channel);
    auto stop=order(Kind::Stop,89,first.challengeA);deliver(stop);
    assert(live);stop.run=m.run;
    // A Stop whose count is below one already taken is refused. A fresh one stops the run.
    Message once=stop;assert(seal(once,handKey,++count));
    Message later=order(Kind::Assign,0,0);assert(seal(later,handKey,++count));
    raw(later);raw(once);assert(live);
    deliver(stop);deliver(m);
    assert(!live && starts==1 && nodeRadio.outgoing.run==88);
    assert(nodeRadio.outgoing.challengeA!=first.challengeA);
    // A Start with the right tag and challenge but a count already passed is refused.
    Message late=order(Kind::Start,99,nodeRadio.outgoing.challengeA);assert(seal(late,handKey,++count));
    deliver(order(Kind::Assign,0,0));raw(late);assert(!live && starts==1);
    // A wrong challenge starts nothing; the right one does.
    deliver(order(Kind::Start,98,first.challengeA));assert(!live && starts==1);
    m=order(Kind::Start,99,nodeRadio.outgoing.challengeA);deliver(m);assert(live && starts==2);
    stopRadio();nodeTick();deliver(m);
    assert(!live && starts==2 && nodeRadio.outgoing.state==State::Idle);
    // With its handheld unheard the channel is given up, and a Start then is refused again.
    Message assigned=order(Kind::Assign,0,0);assert(seal(assigned,handKey,++count));raw(assigned);
    clockMs+=staleMs;nodeTick();assert(nodeRadio.outgoing.channel==0);
    raw(assigned);assert(nodeRadio.outgoing.channel==0);       // that same frame again: a replay
    deliver(order(Kind::Start,100,nodeRadio.outgoing.challengeA));assert(!live && starts==2);
    // The button held three seconds forgets the handheld and its key; a shorter press does not,
    // nor one in a run.
    stopRadio();clockMs+=staleMs;nodeTick();
    button=true;nodeTick();clockMs+=2999;nodeTick();assert(kept==net);
    button=false;nodeTick();button=true;nodeTick();clockMs+=3000;nodeTick();
    assert(kept==0 && nodeRadio.outgoing.network==0 && nodeRadio.outgoing.channel==0);
    uint8_t none[keyBytes]{};assert(!memcmp(keptKey,none,keyBytes) && !memcmp(key,none,keyBytes));
    assert(nodeRadio.outgoing.count==0 && valid(nodeRadio.outgoing));       // untagged again
    // Its old handheld's orders, rightly tagged, are nothing to it now.
    deliver(order(Kind::Assign,0,0));assert(nodeRadio.outgoing.channel==0);
    add(net,nodeId,handKey);assert(kept==0);                   // not while it is still held
    button=false;add(net,nodeId,handKey);assert(kept==net && !memcmp(keptKey,handKey,keyBytes));
    deliver(order(Kind::Assign,0,0));assert(nodeRadio.outgoing.channel==channel);

    // A node whose kept record is there and cannot be read is not a node with no handheld: it takes
    // nobody, however long ADD is open, until its owner holds the button. Then it is a new node.
    keptBroken=true;nodeSetup();nodeTick();
    assert(nodeRadio.outgoing.network==0);
    add(0x2222,nodeId,wrongKey);assert(kept==net);                 // Nothing was written over what could not be read.
    add(net,nodeId,handKey);nodeTick();assert(nodeRadio.outgoing.network==0);
    button=true;nodeTick();clockMs+=3000;nodeTick();assert(kept==0 && !keptBroken);
    button=false;add(0x2222,nodeId,wrongKey);assert(kept==0x2222 && !memcmp(keptKey,wrongKey,keyBytes));

    // A later case. A run starts and the node cannot say so, because the next block of counts
    // will not keep. What it last said, IDLE, must not stay on the air beside a live run.
    net=0x2222;useKey=wrongKey;count=0;
    deliver(order(Kind::Assign,0,0));
    assert(nodeRadio.onAir && nodeRadio.outgoing.channel==channel && nodeRadio.outgoing.state==State::Idle);
    nodeRadio.listening=false;nodeRadio.quietFails=true;nodeTick();
    assert(unsaid && !hasPublished && nodeRadio.onAir);
    nodeRadio.quietFails=false;nodeTick();assert(!nodeRadio.onAir);
    nodeRadio.listening=true;nodeTick();assert(nodeRadio.onAir && !unsaid);
    countRefused=true;counter.next=counter.limit;
    const uint32_t before=starts;
    deliver(order(Kind::Start,120,nodeRadio.outgoing.challengeA));
    assert(live && starts==before+1);
    assert(!nodeRadio.onAir && unsaid);                        // IDLE is off the air
    nodeTick();assert(!nodeRadio.onAir);
    // The run over, it still cannot report, and takes no new run while it cannot.
    stopRadio();nodeTick();assert(!nodeRadio.onAir && unsaid);
    deliver(order(Kind::Start,121,challenge));assert(!live && starts==before+1);
    // The storage answers again: it says how things are, and runs again.
    countRefused=false;nodeTick();
    assert(nodeRadio.onAir && !unsaid && nodeRadio.outgoing.state==State::Idle);
    deliver(order(Kind::Start,122,nodeRadio.outgoing.challengeA));assert(live && starts==before+2);
    nodeTick();assert(nodeRadio.onAir && nodeRadio.outgoing.state==State::Running);
    // A report that will not come off the air is tried again at every tick until it does.
    countRefused=true;counter.next=counter.limit;nodeRadio.quietFails=true;
    stopRadio();nodeTick();assert(unsaid && nodeRadio.onAir);
    const unsigned tries=nodeRadio.quiets;nodeTick();nodeTick();assert(nodeRadio.quiets>=tries+2 && nodeRadio.onAir);
    nodeRadio.quietFails=false;nodeTick();assert(!nodeRadio.onAir && unsaid);
    countRefused=false;nodeTick();assert(nodeRadio.onAir && !unsaid && nodeRadio.outgoing.state==State::Idle);
    const auto oldCount=keptCount;
    nodeRadio={};unreadable=true;nodeSetup();nodeTick();
    assert(keptFault && !bleReady && !nodeRadio.onAir && keptCount==oldCount);
    unreadable=false;nodeSetup();nodeTick();
    assert(nodeRadio.onAir && nodeRadio.outgoing.count>oldCount);

    // More cases. A run starts; the node then cannot listen, so its report comes off the air,
    // and the run ends while it is off. The challenge that started the run is spent all the same.
    stopRadio();nodeTick();
    deliver(order(Kind::Assign,0,0));
    const auto usedChallenge=nodeRadio.outgoing.challengeA;
    const uint32_t ran=starts;
    deliver(order(Kind::Start,130,usedChallenge));assert(live && starts==ran+1);
    nodeRadio.listening=false;nodeTick();assert(!hasPublished);
    nonceRepeats=true;                                          // And the random source repeats itself just then.
    live=false;nodeTick();                                      // The run expires by itself, still unheard.
    nodeRadio.listening=true;nodeTick();
    assert(nodeRadio.onAir && nodeRadio.outgoing.state==State::Idle && nodeRadio.outgoing.challengeA!=usedChallenge);
    deliver(order(Kind::Start,131,usedChallenge));assert(!live && starts==ran+1);

    // The button is read when the count cannot be: the link is forgotten, and the node stays off the air
    // until the count reads. A second press then brings it back with no power cycle.
    assert(kept);
    nodeRadio={};unreadable=true;nodeSetup();nodeTick();assert(!bleReady && kept);
    button=true;nodeTick();clockMs+=3000;nodeTick();assert(kept==0 && !bleReady && !nodeRadio.onAir);
    const auto saves=keptCount;nodeTick();nodeTick();assert(keptCount==saves);
    button=false;nodeTick();unreadable=false;
    button=true;nodeTick();clockMs+=3000;nodeTick();button=false;nodeTick();
    assert(bleReady && nodeRadio.onAir && nodeRadio.outgoing.network==0);
    // The same when Bluetooth did not start: the button forgets, and asks for Bluetooth again.
    add(0x3333,nodeId,handKey);assert(kept==0x3333);
    nodeRadio={};hostUp=false;nodeSetup();nodeTick();assert(!bleReady && kept==0x3333);
    hostUp=true;button=true;nodeTick();clockMs+=3000;nodeTick();button=false;nodeTick();
    assert(kept==0 && bleReady && nodeRadio.onAir);
}
'''
with tempfile.TemporaryDirectory() as work:
    src = Path(work) / 'actor.cpp'
    exe = Path(work) / 'actor'
    src.write_text(prefix + actor + suffix)
    subprocess.run(['c++', '-std=c++17', '-I'+str(root/'nodes'), '-I'+str(root/'tests/shim'), str(src), '-o', str(exe)], check=True)
    for given in ([], ['9']):
        subprocess.run([str(exe)] + given, check=True)
print('One node image, given either channel, passed: joining one handheld only and keeping its key, taking nobody while its kept record cannot be read, untagged, wrongly tagged and replayed frames refused, forgetting both by the button, no start without a channel, duplicate start, wrong-run stop, stop, expiry replay and giving the channel up.')

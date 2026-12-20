#include "../nodes/group.h"
#include <cassert>
using namespace nodekit;
constexpr uint16_t net=0x4F2A;
static const uint8_t key[keyBytes]={9,8,7,6,5,4,3,2,1,1,2,3,4,5,6,7};
static uint32_t sent;        // the nodes' counts: each report a new one
// A report as a node sends it: with a network, sealed under that handheld's key.
static Message report(uint8_t id,unsigned channel,uint16_t challenge,uint16_t network=net){
    Message m;m.channel=uint8_t(network?channel:0);m.idA[2]=id;m.challengeA=challenge;m.network=network;
    if(network)assert(seal(m,key,++sent));
    assert(valid(m));return m;
}
static Group keyed(){Group g;g.network=net;memcpy(g.key,key,keyBytes);return g;}
// Two nodes heard, each given its channel and reporting from it.
static Group idle(uint32_t now){
    Group g=keyed();
    g.hear(report(1,0,62),now);g.hear(report(2,0,93),now);
    assert(!g.ready(now) && !strcmp(g.peers[0].label(now,6),"ASSIGNING"));
    Message a;assert(g.assign(a) && a.channelOf(g.peers[0].id)==6 && a.channelOf(g.peers[1].id)==9);
    g.hear(report(1,6,62),now);g.hear(report(2,9,93),now);
    return g;
}
static void running(Group& g,uint32_t now){
    for(auto& p:g.peers){p.at=now;p.report.run=g.command.run;p.report.state=State::Running;}
    g.tick(now);assert(g.phase==Group::Running);
}
int main(){
    Group none;Message a;assert(!none.assign(a) && !none.swap());
    none.hear(report(1,0,5),10);assert(!none.peers[0].seen);          // a handheld with no number takes nothing
    // A node of another network is never taken. One with none is only noted, until adding is open.
    Group own=keyed();
    own.hear(report(7,0,5,0x1111),10);assert(!own.peers[0].seen && !own.unclaimedNear(10));
    own.hear(report(8,0,5,0),10);assert(!own.peers[0].seen && own.unclaimedNear(10) && !own.unclaimedNear(10+staleMs));
    own.openAdding(20);assert(own.adding(20) && !own.adding(20+addMs));
    own.hear(report(7,0,5,0x1111),30);assert(!own.peers[0].seen);
    own.hear(report(8,0,5,0),30);assert(own.peers[0].seen && own.assign(a) && a.network==net && a.channelOf(own.peers[0].id)==6);
    // While adding is open, a node taken with no network is handed the network and the key.
    Handover h;assert(own.offer(30,h) && h.network==net && h.id[2]==8 && !memcmp(h.key,key,keyBytes) && valid(frame(h)));
    assert(!own.offer(20+addMs,h));                                   // not once adding has closed
    // Taken but not yet carrying the number, it is not ready; once it does, it is.
    own.hear(report(8,6,5,0),40);own.hear(report(9,9,6,net),40);assert(!own.ready(40));
    own.hear(report(8,6,5,net),50);assert(own.ready(50));
    assert(!own.offer(50,h));                                         // nothing to hand over once it has them
    own.hear(report(8,6,5,0),20+addMs);assert(own.peers[0].report.network==net);   // adding closed: the old report stands
    auto g=idle(100);
    assert(g.ready(100)&&!g.ready(4100));
    assert(g.ready(99));  // callback arrived one tick after the UI clock sample
    // A third node is not taken while both are held and heard; it is once one goes quiet.
    g.hear(report(3,0,77),100);assert(g.peers[0].id[2]==1 && g.peers[1].id[2]==2);
    g.hear(report(1,6,62),5000);g.hear(report(3,0,77),5000);
    assert(g.peers[1].id[2]==3 && !g.ready(5000));
    g=idle(100);
    // Swapping hands the channels over; neither is ready until it reports from its new one.
    assert(g.swap() && g.peers[0].id[2]==2 && !g.ready(100));
    assert(g.assign(a) && a.channelOf(g.peers[0].id)==6);
    g.hear(report(2,6,93),100);g.hear(report(1,9,62),100);assert(g.ready(100));
    g=idle(100);
    g.peers[1].seen=false;assert(!g.start(100,42));
    g.peers[1].seen=true;assert(g.start(100,42)&&valid(g.command));
    assert(g.command.challengeA==62 && g.command.challengeB==93 && !g.swap());
    g.hear(report(3,0,77),100);assert(g.peers[1].id[2]==2);
    running(g,400);
    g.stop(800);assert(g.command.kind==Kind::Stop && valid(g.command) && !g.ready(800));
    g.peers[0].report.state=State::Idle;g.tick(900);assert(g.phase==Group::Stopping);
    g.peers[1].report.state=State::Idle;g.tick(901);assert(!strcmp(g.outcome,"STOPPED"));
    g=idle(0);g.start(0,13);
    g.peers[0].report.run=13;g.peers[0].report.state=State::Running;
    g.tick(startMs);assert(g.phase==Group::Stopping);
    g.tick(2*startMs);assert(!strcmp(g.outcome,"STOP UNCONFIRMED"));
    g=idle(UINT32_MAX-10);assert(g.start(UINT32_MAX-10,57));running(g,12);
    for(auto& p:g.peers){p.at=durationMs;p.report.state=State::Idle;}
    g.tick(durationMs);assert(!strcmp(g.outcome,"EXPIRED"));
    // Tags and counts. A report of this network that is untagged, tagged under another key, from
    // another network, or carrying a count already heard, is not heard.
    g=idle(100);
    Message fresh=report(1,6,62);
    Message untagged=fresh;untagged.count=0;memset(untagged.tag,0,tagBytes);
    g.hear(untagged,200);assert(g.peers[0].at==100);
    uint8_t wrong[keyBytes]{};wrong[0]=1;
    Message forged=fresh;assert(seal(forged,wrong,fresh.count+100));
    g.hear(forged,200);assert(g.peers[0].at==100);
    Message elsewhere=fresh;elsewhere.network=0x1111;assert(seal(elsewhere,key,fresh.count+100));
    g.hear(elsewhere,200);assert(g.peers[0].at==100);                 // the right key, but not this network
    g.hear(fresh,200);assert(g.peers[0].at==200 && g.peers[0].count==fresh.count);
    g.hear(fresh,300);assert(g.peers[0].at==200);                     // the same frame again: a replay
    Message older=report(1,6,62);Message newer=report(1,6,62);
    g.hear(newer,400);g.hear(older,500);assert(g.peers[0].at==400);   // an older count after a newer
    Group plain;plain.network=net;                                    // a handheld without its key hears no keyed node
    plain.hear(report(1,0,5),10);assert(!plain.peers[0].seen);
    // A run token is carried in 16 bits: never 0 and never the same run twice in a row.
    g=idle(100);assert(g.start(100,0x10001) && g.command.run==1);   // folds to 0: taken as 1
    g.phase=Group::Idle;assert(g.start(100,1) && g.command.run==2);   // 1 again: the next instead
    g.phase=Group::Idle;assert(g.start(100,0x10000) && g.command.run==1);
    // Shapes refused: a Start without ids, a report from channel 7, an old version, one id twice.
    Message bad;bad.kind=Kind::Start;bad.network=net;bad.run=1;bad.challengeA=bad.challengeB=1;assert(!valid(bad));
    bad=report(1,0,5);bad.channel=7;assert(!valid(bad));
    bad=report(1,0,5);bad.signature[1]=3;assert(!valid(bad));
    bad={};bad.kind=Kind::Assign;bad.network=net;bad.idA[0]=bad.idB[0]=4;assert(!valid(bad));
    bad={};bad.kind=Kind::Assign;bad.idA[0]=4;assert(!valid(bad));bad.network=net;assert(valid(bad));
    bad=report(1,0,5);bad.state=State::Running;bad.run=3;assert(!valid(bad));
}

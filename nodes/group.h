#pragma once
#include "seal.h"
#include <cstdio>

namespace nodekit {
struct Peer {
    Message report{};
    uint32_t at=0,count=0;   // count: the highest this node has sent, so an older frame is refused
    bool seen=false;
    uint8_t id[3]{};
    uint32_t age(uint32_t now) const {
        // A UI snapshot can precede a concurrent radio callback by a few ticks.
        return at-now<1000u ? 0u : now-at;
    }
    bool fresh(uint32_t now) const {return seen && age(now)<staleMs;}
    // Heard lately, idle or not, and working the channel this slot gives it.
    bool settled(uint32_t now,unsigned channel) const {return fresh(now) && report.channel==channel;}
    const char* label(uint32_t now,unsigned channel) const {
        if(!seen)return "SEARCHING";
        if(!fresh(now))return "LOST CONTACT";
        if(report.channel!=channel)return "ASSIGNING";
        return report.state==State::Idle?"IDLE":report.state==State::Running?"RUNNING":"FAULT";
    }
    void name(char out[7]) const {snprintf(out,7,"%02X%02X%02X",id[0],id[1],id[2]);}
};
// The handheld's side. Slot 0 is channel 6 and slot 1 is channel 9; the first node heard
// takes the first free slot. A third node is not taken while both are held and heard.
// Only a node carrying this handheld's network number, with a tag this handheld's key gives
// and a count above its last, is heard, or, while the owner has adding open, one that carries
// no network yet; a node of another network is never taken.
class Group {
public:
    enum Phase { Idle, Starting, Running, Stopping };
    static constexpr unsigned channelOf(unsigned slot) {return slot?9:6;}
    Peer peers[2];
    Phase phase=Idle;
    const char* outcome="NO RUN";
    Message command{};
    uint32_t began=0,stoppingAt=0;
    bool incomplete=false;
    uint16_t network=0,lastRun=0;
    uint8_t key[keyBytes]{};
    uint32_t addingSince=0,newAt=0;
    bool addOpen=false,newHeard=false;
    void openAdding(uint32_t now){if(phase==Idle){addOpen=true;addingSince=now;}}
    bool adding(uint32_t now) const {return addOpen && now-addingSince<addMs;}
    // A node with no network was heard lately: the page can offer to add it.
    bool unclaimedNear(uint32_t now) const {return newHeard && now-newAt<staleMs;}
    void hear(const Message& report,uint32_t at){
        if(report.kind!=Kind::Report || !valid(report) || !network)return;
        if(!report.network){newHeard=true;newAt=at;if(!adding(at))return;}
        else if(report.network!=network || !sealed(report,key))return;
        Peer* into=nullptr;
        for(auto& p:peers)if(p.seen && !memcmp(p.id,report.idA,3))into=&p;
        if(into && report.network && report.count<=into->count)return;   // replayed or out of date
        if(!into && phase==Idle){
            for(auto& p:peers)if(!into && !p.seen)into=&p;
            for(auto& p:peers)if(!into && !p.fresh(at))into=&p;
        }
        if(!into)return;
        into->report=report;into->at=at;into->seen=true;into->count=report.count;memcpy(into->id,report.idA,3);
    }
    // While adding is open, a node held with no network yet is handed this handheld's network
    // and key, one node at a time. That frame is in the clear: the only moment the key is sent.
    bool offer(uint32_t now,Handover& out) const {
        if(phase!=Idle || !adding(now) || !network || blank(key,keyBytes))return false;
        for(const auto& p:peers)
            if(p.fresh(now) && !p.report.network){
                out={};out.network=network;memcpy(out.id,p.id,3);memcpy(out.key,key,keyBytes);
                return true;
            }
        return false;
    }
    bool ready(uint32_t now) const {
        for(unsigned i=0;i<2;++i)
            if(peers[i].report.network!=network||!peers[i].settled(now,channelOf(i))||peers[i].report.state!=State::Idle)return false;
        return phase==Idle;
    }
    // What the handheld says while nothing runs: who holds which channel. False with no node.
    bool assign(Message& out) const {
        out={};out.kind=Kind::Assign;out.network=network;
        if(peers[0].seen)memcpy(out.idA,peers[0].id,3);
        if(peers[1].seen)memcpy(out.idB,peers[1].id,3);
        return valid(out);
    }
    bool swap(){
        if(phase!=Idle || !(peers[0].seen||peers[1].seen))return false;
        const Peer first=peers[0];peers[0]=peers[1];peers[1]=first;return true;
    }
    bool start(uint32_t now,uint32_t token){
        // The wire carries a 16-bit run: never 0, never the last one.
        uint16_t run=uint16_t(token^(token>>16));
        if(!token || !ready(now))return false;
        if(!run || run==lastRun)run=uint16_t(lastRun+1)?uint16_t(lastRun+1):1;
        lastRun=run;
        command={};command.kind=Kind::Start;command.run=run;command.network=network;addOpen=false;
        memcpy(command.idA,peers[0].id,3);memcpy(command.idB,peers[1].id,3);
        command.challengeA=peers[0].report.challengeA;command.challengeB=peers[1].report.challengeA;
        began=now;phase=Starting;incomplete=false;outcome="STARTING";return true;
    }
    void stop(uint32_t now,bool failed=false){
        if(phase==Idle || phase==Stopping)return;
        command.kind=Kind::Stop;stoppingAt=now;phase=Stopping;incomplete|=failed;outcome="STOPPING";
    }
    void tick(uint32_t now){
        if(phase==Idle)return;
        unsigned active=0,idle=0;
        for(auto& p:peers){
            if(!p.fresh(now)||p.report.state==State::Fault){stop(now,true);continue;}
            if(p.report.run==command.run){
                active+=p.report.state==State::Running;
                idle+=p.report.state==State::Idle;
            }
        }
        if(phase==Starting && active==2){phase=Running;outcome="RUNNING";}
        if(phase==Starting && now-began>=startMs)stop(now,true);
        if(phase==Running && active<2 && now-began<durationMs)stop(now,true);
        if(phase==Running && now-began>=durationMs+startMs)stop(now,idle!=2);
        if(phase==Running && idle==2){phase=Idle;outcome="EXPIRED";}
        if(phase==Stopping && (idle==2 || now-stoppingAt>=startMs)){
            phase=Idle;
            outcome=idle!=2?"STOP UNCONFIRMED":incomplete?"INCOMPLETE":"STOPPED";
        }
    }
};
}

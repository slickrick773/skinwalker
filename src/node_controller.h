#pragma once
#include "../nodes/link.h"
#include "../nodes/group.h"
#include "../nodes/talk.h"
#include "../nodes/kept_prefs.h"
#include <Preferences.h>
#include <esp_random.h>

class NodeController {
    nodekit::Radio radio;
    nodekit::Talk<nodekit::Radio> talk{radio};      // What is said, and that it stops being said (nodes/talk.h).
    nodekit::Counter& counter=talk.counter;
    bool open=false,link=false;
    static bool keepCount(uint32_t top){
        Preferences p;
        if(!p.begin("sk-nodes",false))return false;
        const bool ok=p.putULong("count",top)==sizeof top;
        p.end();return ok;
    }
    // A number and a key made at random and kept in one write. 0 if they could not be kept: no network.
    static uint16_t make(nodekit::PrefStore& store,uint8_t key[nodekit::keyBytes]){
        uint16_t n;
        do esp_fill_random(key,nodekit::keyBytes);while(nodekit::blank(key,nodekit::keyBytes));
        do n=uint16_t(esp_random());while(!n);
        if(nodekit::writeKept(store,n,key))return n;
        memset(key,0,nodekit::keyBytes);return 0;
    }
public:
    nodekit::Group& group=talk.group;
    // This handheld's own number and key, made once at random and kept. Nodes it adds carry them.
    // The record is there and could not be read, or the storage would not open. No network is made on a
    // new key then: the nodes already added hold the old one. Cleared only by the owner (renew()).
    bool keptFault=false,hostReady=false;
    void load(){
        Preferences p;
        if(!p.begin("sk-nodes",false)){keptFault=true;return;}
        nodekit::PrefStore store{p,"sk-nodes"};
        if(!store.readCount(counter)){p.end();keptFault=true;return;}
        uint16_t n=0;uint8_t key[nodekit::keyBytes]{};
        const auto state=nodekit::readKept(store,n,key);
        keptFault=state==nodekit::KeptState::Fault;
        if(state==nodekit::KeptState::None)n=make(store,key);
        p.end();
        // Without a kept key there is no network: nothing is added and nothing obeys.
        group.network=n;memcpy(group.key,key,sizeof key);
        if(!n)memset(group.key,0,sizeof group.key);
    }
    // The owner's answer to a fault (DEFAULTS, RESET): a new number and key in place of what could not be
    // read. Every node added before has to be made to forget (its button held) and be added again.
    // Does nothing unless there is a fault. What is kept is read once more first: the fault may have been
    // the count, or a read that failed once, and a record that reads well now is kept as it is. Only one
    // that still cannot be read is replaced (a healthy pairing was thrown
    // away with it).
    bool renew(){
        if(!keptFault)return false;
        Preferences p;
        if(!p.begin("sk-nodes",false))return false;
        nodekit::PrefStore store{p,"sk-nodes"};
        if(!store.readCount(counter)){p.end();return false;}
        uint16_t n=0;uint8_t key[nodekit::keyBytes]{};
        const auto state=nodekit::readKept(store,n,key);
        if(state==nodekit::KeptState::Fault)n=nodekit::forgetKept(store)?make(store,key):0;
        else if(state==nodekit::KeptState::None)n=make(store,key);
        p.end();
        if(!n)return false;
        keptFault=false;group.network=n;memcpy(group.key,key,sizeof key);
        return true;
    }
    bool enabled() const{return open;}
    // The radio would not stop sending when told to: said on the page, and tried again every tick.
    bool fault() const{return talk.stuck;}
    const char* linkLabel() const{return talk.stuck?"RADIO FAULT":keptFault?"KEY FAULT":!group.network?"NO NETWORK":link?"LISTENING":"UNAVAILABLE";}
    void enter(){open=true;talk.fresh();for(auto& peer:group.peers)peer={};group.addOpen=group.newHeard=false;}
    void leave(){talk.stuck=hostReady && !radio.close();talk.fresh();open=link=false;}
    void tick(){
        if(!hostReady)return;
        if(talk.stuck)talk.silence();
        if(!open)return;
        link=radio.listen();
        nodekit::Message report;uint32_t at;
        for(unsigned i=0;i<nodekit::Radio::reportSlots;++i)
            if(radio.report(i,report,at))group.hear(report,at);
        // A BLE callback can arrive after the loop sampled now. Take the clock
        // after copying reports so unsigned ages cannot wrap to a false timeout.
        talk.tick(millis(),keepCount);
    }
};

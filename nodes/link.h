#pragma once
#include "wire.h"
#include <Arduino.h>
#include <BLEDevice.h>
#include <host/ble_gap.h>
#include <mutex>

namespace nodekit {
// The radio takes a message on its signature, version and shape. Its tag and count are checked
// by whoever holds the key: Group on the handheld, the node's own tick (seal.h, wire.h). What
// bounds a node is also in its own firmware: it sends only its fixtures, for at most durationMs
// a start, and only for a run and challenge it holds.
class Radio {
public:
    static constexpr unsigned reportSlots = 4;   // The two nodes held, and room to notice others.
private:
    std::mutex mutex;
    Message reports[reportSlots]{}, order{};
    uint32_t stamps[reportSlots]{}, orderAt = 0;
    bool unread[reportSlots]{}, used[reportSlots]{}, orderUnread = false;
    bool advertising = false, listening = false;
    static int event(ble_gap_event* e, void* ctx) {
        if (e->type != BLE_GAP_EVENT_DISC) return 0;
        auto& self=*static_cast<Radio*>(ctx);
        const auto& d=e->disc;
        // One private manufacturer field. Discard unrelated advertisements before decoding.
        if (d.length_data != 4+sizeof(Message) || d.data[0]!=3+sizeof(Message) || d.data[1]!=0xff ||
            d.data[2]!=0xff || d.data[3]!=0xff) return 0;
        Message m;
        memcpy(&m,d.data+4,sizeof m);
        if (!valid(m)) return 0;
        const uint32_t now=millis();
        std::lock_guard<std::mutex> guard(self.mutex);
        if (m.kind != Kind::Report) { self.order=m; self.orderAt=now; self.orderUnread=true; return 0; }
        unsigned at=reportSlots, oldest=0;
        for (unsigned i=0;i<reportSlots;++i) {
            if (self.used[i] && !memcmp(self.reports[i].idA,m.idA,3)) { at=i; break; }
            if (!self.used[i]) { if (at==reportSlots) at=i; }
            else if (now-self.stamps[i] > now-self.stamps[oldest] || !self.used[oldest]) oldest=i;
        }
        if (at==reportSlots) at=oldest;
        self.reports[at]=m; self.stamps[at]=now; self.unread[at]=self.used[at]=true;
        return 0;
    }
public:
    bool listen() {
        if(listening && ble_gap_disc_active())return true;
        ble_gap_disc_params p{}; p.passive=1;p.itvl=80;p.window=48;
        listening=ble_gap_disc(BLE_OWN_ADDR_PUBLIC,BLE_HS_FOREVER,&p,event,this)==0;
        return listening;
    }
    bool send(const Message& m) {
        uint8_t data[4+sizeof(Message)]={3+sizeof(Message),0xff,0xff,0xff};
        if(!valid(m))return false;
        memcpy(data+4,&m,sizeof m);
        if(!quiet())return false;
        if(ble_gap_adv_set_data(data,sizeof data))return false;
        ble_gap_adv_params p{};p.conn_mode=BLE_GAP_CONN_MODE_NON;p.disc_mode=BLE_GAP_DISC_MODE_NON;
        p.itvl_min=128;p.itvl_max=160;
        advertising=ble_gap_adv_start(BLE_OWN_ADDR_PUBLIC,nullptr,BLE_HS_FOREVER,&p,nullptr,nullptr)==0;
        return advertising;
    }
    // Stop sending and keep listening. False if the radio would not stop.
    bool quiet() {
        if(advertising && ble_gap_adv_active() && ble_gap_adv_stop())return false;
        advertising=false;return true;
    }
    bool transmitting() const { return advertising && ble_gap_adv_active(); }
    // A node's newest report, once. Slots are by node, in the order first heard.
    bool report(unsigned i,Message& m,uint32_t& at) {
        std::lock_guard<std::mutex> guard(mutex);
        if(i>=reportSlots || !unread[i])return false;
        m=reports[i];at=stamps[i];unread[i]=false;return true;
    }
    // The handheld's newest Assign, Start or Stop, once.
    bool command(Message& m,uint32_t& at) {
        std::lock_guard<std::mutex> guard(mutex);
        if(!orderUnread)return false;
        m=order;at=orderAt;orderUnread=false;return true;
    }
    // False if the radio would not stop sending: it is then still held to be sending, so quiet() can be tried again.
    bool close() {
        if(listening && ble_gap_disc_active())ble_gap_disc_cancel();
        const bool stopped=quiet();
        listening=false;
        std::lock_guard<std::mutex> guard(mutex);
        memset(unread,0,sizeof unread);memset(used,0,sizeof used);orderUnread=false;
        return stopped;
    }
};
inline uint16_t nonce(){uint16_t n;do {n=uint16_t(esp_random());} while(!n);return n;}
}

// Skinwalker is free software under the GNU General Public License, version 3, with an additional permission
// under section 7 for Espressif's compiled libraries. The terms are in LICENSE and README.md.
// Standalone synthetic Wi-Fi fixture. No detector code or rules change.
#include <Arduino.h>
#include <esp_wifi.h>
#include <esp_event.h>
#include <esp_netif.h>
#include "beacon.h"
#ifdef SKINWALKER_NODE
#include <BLEDevice.h>  // PlatformIO dependency discovery
#include "../../../kit/platform/esp32-c5/ble_host.h"
#include <Preferences.h>
#include "../../../nodes/kept_prefs.h"
#endif
static bool ready=false,live=false,fault=false,load=false,radioStarted=false;static uint32_t began=0,told=0,lastTx=0;
static unsigned requested=0,accepted=0,failed=0,indexAt=0,backpressure=0;static int lastError=0;static uint8_t channel=0;
#ifndef WINDOW_CHANNEL
#define WINDOW_CHANNEL 0
#endif
static_assert(WINDOW_CHANNEL == 0 || WINDOW_CHANNEL == 6 || WINDOW_CHANNEL == 9);
// The channel this board loads: fixed by the build for the bench actors, given by the
// handheld for a node (0 until then).
static uint8_t windowChannel=WINDOW_CHANNEL;
static uint32_t offeredWindows;
static const uint8_t marker[]={221,4,0xfa,0x0b,0xbc,0x0d};
static bool stopRadio(){const auto rc=esp_wifi_stop();if(rc==ESP_OK||rc==ESP_ERR_WIFI_NOT_STARTED){live=false;radioStarted=false;return true;}fault=true;radioStarted=true;return false;}
static bool checked(unsigned stage,esp_err_t rc){if(rc==ESP_OK)return true;lastError=int(rc);Serial.printf("WIFI_BENCH,stage=%u,last_error=%d\n",stage,int(rc));return false;}
struct ApFixture { char command; const char* name; uint8_t channel; };
static constexpr ApFixture apFixtures[] = {
 {'k',"Cradlepoint SYNTH",6},
 {'a',"AXON-SYNTH",1}, {'x',"AXONXSYNTH",1},
 {'f',"Flock-SYNTH",1}, {'g',"FlocX-SYNTH",1},
 {'p',"Pineapple_SYNTH",6}, {'n',"PineapplX_SYNTH",6},
 {'2',"AB2-SYNTH",1}, {'b',"AB2XSYNTH",1},
 {'3',"AB3-SYNTH",1}, {'c',"AB3XSYNTH",1},
 {'4',"AB4-SYNTH",1}, {'d',"AB4XSYNTH",1},
};
static const ApFixture* apFixture(char command) {
 for(const auto& fixture : apFixtures)
   if(fixture.command==command) return &fixture;
 return nullptr;
}
static bool beginRole(char role){
 if(!ready||fault||!stopRadio())return false;
 if(!checked(2,esp_wifi_set_vendor_ie(false,WIFI_VND_IE_TYPE_BEACON,WIFI_VND_IE_ID_0,nullptr)))return false;
 load=role=='l';channel=load && windowChannel ? windowChannel : (role=='t'?165:6);wifi_config_t cfg{};
 const char* name=role=='t'?"BENCH LATE":load?"BENCH LOAD CTRL":"BENCH EARLY";
 if(const auto* fixture=apFixture(role)) {
   name=fixture->name;
   channel=fixture->channel;
 }
 if(load && channel==9)name="BENCH SECOND CTRL";
 memcpy(cfg.ap.ssid,name,strlen(name));cfg.ap.ssid_len=strlen(name);strcpy((char*)cfg.ap.password,"synthetic-only");
 cfg.ap.channel=channel;cfg.ap.authmode=WIFI_AUTH_WPA2_PSK;cfg.ap.max_connection=1;cfg.ap.beacon_interval=100;
 uint8_t address[]={0x02,0,0,static_cast<uint8_t>(channel==9?0x51:0x50),0,static_cast<uint8_t>(role)};
 // The band API requires a started driver. Prime it in station mode without
 // connecting or scanning, then configure the AP on its final band/channel.
 if(!checked(11,esp_wifi_set_mode(WIFI_MODE_STA))||!checked(12,esp_wifi_start()))return false;
 radioStarted=true;
 if(!checked(6,esp_wifi_set_band_mode(channel>14?WIFI_BAND_MODE_5G_ONLY:WIFI_BAND_MODE_2G_ONLY)))return false;
 if(!stopRadio()||!checked(13,esp_wifi_set_mode(WIFI_MODE_AP)))return false;
 if(!checked(3,esp_wifi_set_mac(WIFI_IF_AP,address))||!checked(4,esp_wifi_set_config(WIFI_IF_AP,&cfg)))return false;
 if(!checked(5,esp_wifi_start()))return false;live=true;radioStarted=true;
 if(!checked(7,esp_wifi_set_channel(channel,WIFI_SECOND_CHAN_NONE))){stopRadio();return false;}
 uint8_t actual=0;wifi_second_chan_t secondary;
 if(!checked(8,esp_wifi_get_channel(&actual,&secondary))||actual!=channel){stopRadio();return false;}
 if(!checked(10,esp_wifi_set_vendor_ie(role=='t',WIFI_VND_IE_TYPE_BEACON,WIFI_VND_IE_ID_0,role=='t'?marker:nullptr))){stopRadio();return false;}
 offeredWindows=0;began=millis();lastTx=micros();requested=accepted=failed=indexAt=backpressure=0;lastError=0;
 Serial.printf("WIFI_BENCH,started=1,channel=%u,load=%d,elapsed_ms=0\n",channel,load);return true;
}
#ifdef SKINWALKER_NODE
#include <esp_mac.h>
static void nodeIdentity(uint8_t out[3]){
 uint8_t mac[6]{};esp_read_mac(mac,ESP_MAC_BASE);memcpy(out,mac+3,3);
 if(!out[0]&&!out[1]&&!out[2])out[2]=1;
}
// The handheld this node belongs to, and its key, are kept across power as one record (nodes/kept.h); a
// web flash leaves it in place. A record that is there and cannot be read is a fault, not "no handheld":
// the node then joins nobody until its button is held.
static nodekit::KeptState loadLink(uint16_t& n,uint8_t key[16]){
 Preferences p;n=0;memset(key,0,16);
 if(!p.begin("sk-node",false))return nodekit::KeptState::Fault;
 nodekit::PrefStore store{p,"sk-node"};
 const auto state=nodekit::readKept(store,n,key);
 p.end();return state;
}
// n 0 forgets. Otherwise the number and the key are kept in one write.
static bool saveLink(uint16_t n,const uint8_t* key){
 Preferences p;if(!p.begin("sk-node",false))return false;
 nodekit::PrefStore store{p,"sk-node"};
 const bool ok=n?nodekit::writeKept(store,n,key):nodekit::forgetKept(store);
 p.end();return ok;
}
// The top of the block of counts this node may use; see nodekit::Counter.
static bool loadCount(nodekit::Counter& counter){
    Preferences p;
    nodekit::PrefStore store{p,"sk-node"};
    return store.readCount(counter);
}
static bool saveCount(uint32_t c){Preferences p;if(!p.begin("sk-node",false))return false;const bool ok=p.putULong("count",c)==sizeof c;p.end();return ok;}
// The XIAO's BOOT button: the chip's GPIO28, low while pressed.
static bool forgetHeld(){static bool set=false;if(!set){pinMode(28,INPUT_PULLUP);set=true;}return digitalRead(28)==LOW;}
#include "node_role.h"
#endif
#ifndef SKINWALKER_BUILD
#define SKINWALKER_BUILD "DEV"
#endif
// What the flasher reads out of a built image before writing it: whose program, for which board, from which commit.
extern const char imageMark[];
#ifdef SKINWALKER_NODE
const char imageMark[]="SKINWALKER-IMAGE kind=skinwalker-node build=" SKINWALKER_BUILD;
#else
const char imageMark[]="SKINWALKER-IMAGE kind=bench build=" SKINWALKER_BUILD;
#endif
void setup(){Serial.begin(115200);Serial.setTxTimeoutMs(0);
 Serial.println(imageMark);
#ifdef SKINWALKER_NODE
 nodeSetup();
#endif
 const auto net=esp_netif_init(),events=esp_event_loop_create_default();
 if((net!=ESP_OK&&net!=ESP_ERR_INVALID_STATE)||(events!=ESP_OK&&events!=ESP_ERR_INVALID_STATE))return;
 if(!esp_netif_create_default_wifi_ap())return;
 wifi_init_config_t init=WIFI_INIT_CONFIG_DEFAULT();init.nvs_enable=0;
 ready=esp_wifi_init(&init)==ESP_OK&&esp_wifi_set_storage(WIFI_STORAGE_RAM)==ESP_OK&&esp_wifi_set_mode(WIFI_MODE_AP)==ESP_OK&&esp_wifi_set_country_code("US",true)==ESP_OK;
 Serial.printf("WIFI_BENCH,ready=%d,live=0\n",ready);
}
static void offerWindow(unsigned elapsed) {
 const unsigned ordinal = elapsed / 6000;
 const unsigned offset = (ordinal * 1597 + 1381) % 3500;
 const unsigned phase = elapsed % 6000;
 if (ordinal >= 20 || phase < offset || phase >= offset + 2000) return;
 uint8_t frame[96];
 const auto length = loadBeacon(ordinal, frame, sizeof(frame));
 if (!length) return;
 frame[13] = frame[19] = channel == 6 ? 0x41 : 0x42;
 frame[length - 1] = channel;
 const auto status = esp_wifi_80211_tx(WIFI_IF_AP, frame, length, true);
 if (status == ESP_OK) offeredWindows |= 1u << ordinal;
 else if (status != ESP_ERR_NO_MEM) { checked(21,status); fault=true; stopRadio(); }
}
void loop(){
#ifdef SKINWALKER_NODE
 nodeTick();
#else
 if(Serial.available()){const char command=Serial.read();if(command=='0')stopRadio();else if(command=='6'||command=='t'||command=='l'||apFixture(command)){if(!beginRole(command)){fault=true;stopRadio();Serial.println("WIFI_BENCH,start_failed=1");}}}
#endif
 if((live&&millis()-began>=120000)||(fault&&radioStarted))stopRadio();
 if(live && load && windowChannel==9 && uint32_t(micros()-lastTx)>=120000) {
   lastTx=micros();offerWindow(millis()-began);
 }
 if(live&&load&&windowChannel!=9&&uint32_t(micros()-lastTx)>=2500){lastTx=micros();uint8_t frame[96];const auto length=loadBeacon(indexAt,frame,sizeof frame);indexAt=(indexAt+1)%40;++requested;
 const esp_err_t rc=length?esp_wifi_80211_tx(WIFI_IF_AP,frame,length,true):ESP_ERR_INVALID_ARG;
 if(windowChannel==6 && indexAt==0)offerWindow(millis()-began);
 if(rc==ESP_OK)++accepted;else{++failed;lastError=int(rc);if(rc==ESP_ERR_NO_MEM)++backpressure;else{checked(20,rc);fault=true;stopRadio();}}}
 if(millis()-told>=1000){told=millis();if(windowChannel)Serial.printf("PULSE,role=%u,version=1,ready=%u,offered=%lu\n",unsigned(windowChannel),unsigned(ready&&!fault),(unsigned long)offeredWindows);Serial.printf("WIFI_BENCH,live=%d,channel=%u,load=%d,requested=%u,accepted=%u,failed=%u,backpressure=%u,last_error=%d,error=%d,elapsed_ms=%lu\n",live,channel,load,requested,accepted,failed,backpressure,lastError,fault,(unsigned long)(millis()-began));}
 delay(1);
}

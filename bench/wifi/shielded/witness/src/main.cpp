#include <Arduino.h>
#include <WiFi.h>
#include <esp_wifi.h>
#include <atomic>
#include "batch_cases.h"
static std::atomic<unsigned> counts[sizeof(cases)/sizeof(*cases)]{};
static bool ready;
static void observe(void* data,wifi_promiscuous_pkt_type_t type){
 if(type!=WIFI_PKT_MGMT)return;
 auto* packet=static_cast<wifi_promiscuous_pkt_t*>(data);
 auto* f=packet->payload;
 // The archived actor names its network "SYNTH Vnn"; the handheld's pads, since the marker
 // was dropped, name the same case "Vnn". Either counts, and the address must be the case's.
 if(packet->rx_ctrl.channel!=1||f[0]!=0x80||f[36]!=0)return;
 const unsigned length=f[37];
 const bool archived=length==9&&!memcmp(f+38,"SYNTH V",7), handheld=length==3&&f[38]=='V';
 if(!(archived||handheld)||packet->rx_ctrl.sig_len<38+length+4)return;
 const uint8_t* digits=f+38+length-2;
 if(digits[0]<'0'||digits[0]>'9'||digits[1]<'0'||digits[1]>'9')return;
 unsigned i=(digits[0]-'0')*10+(digits[1]-'0');
 if(i>=sizeof(cases)/sizeof(*cases))return;
 auto& item=cases[i];
 if(!memcmp(f+38,archived?item.name:item.name+6,length)&&!memcmp(f+10,item.address,6)&&!memcmp(f+16,item.address,6))++counts[i];
}
void setup(){Serial.begin(115200);WiFi.persistent(false);wifi_promiscuous_filter_t f{};f.filter_mask=WIFI_PROMIS_FILTER_MASK_MGMT;
 ready=WiFi.mode(WIFI_STA)&&esp_wifi_set_band_mode(WIFI_BAND_MODE_2G_ONLY)==ESP_OK&&esp_wifi_set_channel(1,WIFI_SECOND_CHAN_NONE)==ESP_OK&&esp_wifi_set_promiscuous_filter(&f)==ESP_OK&&esp_wifi_set_promiscuous_rx_cb(observe)==ESP_OK&&esp_wifi_set_promiscuous(true)==ESP_OK;}
void loop(){if(Serial.read()=='?'){Serial.printf("WREADY,%d\n",ready);for(unsigned i=0;i<sizeof(cases)/sizeof(*cases);++i)if(counts[i].load())Serial.printf("W,%u,%u\n",i,counts[i].load());Serial.println("WEND");}delay(5);}

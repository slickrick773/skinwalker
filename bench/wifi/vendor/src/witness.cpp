#include <Arduino.h>
#include <WiFi.h>
#include <esp_wifi.h>
#include <cstring>
#include <freertos/FreeRTOS.h>
#include <freertos/queue.h>
struct Sample { char prefix[10]; };
static QueueHandle_t samples;
static void hear(void* data, wifi_promiscuous_pkt_type_t type) {
    if(type!=WIFI_PKT_MGMT)return;
    const auto* packet=static_cast<const wifi_promiscuous_pkt_t*>(data);
    const auto* f=packet->payload;
    constexpr uint8_t source[]={2,0,0,0x50,0,0x77};
    constexpr char label[]="SYNTH OUI ";
    if(packet->rx_ctrl.channel!=6 || packet->rx_ctrl.sig_len<42 || f[0]!=0x80 ||
       memcmp(f+10,source,6) || memcmp(f+16,source,6) || f[36]!=0)return;
    const unsigned size=f[37];
    if(size!=16 && size!=17 && size!=19)return;
    if(packet->rx_ctrl.sig_len<38+size+4 || memcmp(f+38,label,10))return;
    Sample s{};
    memcpy(s.prefix,f+48,size-10);
    if(strspn(s.prefix,"0123456789ABCDEF")!=size-10)return;
    xQueueSend(samples,&s,0);
}
void setup(){
    Serial.begin(115200);Serial.setTxTimeoutMs(0);WiFi.persistent(false);
    samples=xQueueCreate(12,sizeof(Sample));
    wifi_promiscuous_filter_t filter{};filter.filter_mask=WIFI_PROMIS_FILTER_MASK_MGMT;
    bool ok=samples && WiFi.mode(WIFI_STA) && esp_wifi_set_channel(6,WIFI_SECOND_CHAN_NONE)==ESP_OK &&
       esp_wifi_set_promiscuous_filter(&filter)==ESP_OK && esp_wifi_set_promiscuous_rx_cb(hear)==ESP_OK &&
       esp_wifi_set_promiscuous(true)==ESP_OK;
    Serial.println(ok?"V1,READY":"V1,FAULT");
}
void loop(){
    Sample s{};
    if(samples && xQueueReceive(samples,&s,pdMS_TO_TICKS(100))==pdTRUE)
        Serial.printf("V1,HEARD,%s\n",s.prefix);
    else delay(1);
}

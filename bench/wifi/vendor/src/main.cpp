// Prefix transport for the isolated detector bench. No registered address is
// assigned to a radio. The prefix and width travel as labeled fixture data.
#include <Arduino.h>
#include <esp_event.h>
#include <esp_netif.h>
#include <esp_wifi.h>
#include <cstring>
static constexpr uint8_t localAddress[] = {2,0,0,0x50,0,0x77};
static bool ready, live, fault;
static uint32_t started;
static char input[20];
static unsigned used;
static bool discard;

static void stop() {
    const auto rc = esp_wifi_stop();
    live = rc != ESP_OK && rc != ESP_ERR_WIFI_NOT_STARTED;
    fault = live;
    Serial.println(live ? "V1,FAULT" : "V1,IDLE");
}
static void selectPrefix(const char* prefix) {
    const size_t digits = strlen(prefix);
    if ((digits != 6 && digits != 7 && digits != 9) ||
        strspn(prefix,"0123456789ABCDEF") != digits) {
        Serial.println("V1,INVALID");
        return;
    }
    if (live || fault) stop();
    if (!ready || fault) { Serial.println("V1,START_FAILED"); return; }
    char name[32];
    snprintf(name,sizeof name,"SYNTH OUI %s",prefix);
    // No scan or association is requested. Only start the AP after its identity is set.
    wifi_config_t cfg{};
    memcpy(cfg.ap.ssid,name,strlen(name));cfg.ap.ssid_len=strlen(name);
    memcpy(cfg.ap.password,"synthetic-only",14);cfg.ap.authmode=WIFI_AUTH_WPA2_PSK;
    cfg.ap.channel=6;cfg.ap.max_connection=1;cfg.ap.beacon_interval=100;
    if (esp_wifi_set_mode(WIFI_MODE_AP)!=ESP_OK ||
        esp_wifi_set_mac(WIFI_IF_AP,const_cast<uint8_t*>(localAddress))!=ESP_OK ||
        esp_wifi_set_config(WIFI_IF_AP,&cfg)!=ESP_OK || esp_wifi_start()!=ESP_OK) {
        stop();Serial.println("V1,START_FAILED");return;
    }
    started=millis();live=true;
    Serial.printf("V1,LIVE,%s\n",prefix);
}
void setup() {
    Serial.begin(115200);Serial.setTxTimeoutMs(0);
    auto net=esp_netif_init(), events=esp_event_loop_create_default();
    if((net!=ESP_OK && net!=ESP_ERR_INVALID_STATE) ||
       (events!=ESP_OK && events!=ESP_ERR_INVALID_STATE) || !esp_netif_create_default_wifi_ap()) return;
    wifi_init_config_t init=WIFI_INIT_CONFIG_DEFAULT();init.nvs_enable=0;
    ready=esp_wifi_init(&init)==ESP_OK && esp_wifi_set_storage(WIFI_STORAGE_RAM)==ESP_OK;
}
void loop() {
    while(Serial.available()) {
        int c=Serial.read();
        if(c=='\r')continue;
        if(c=='\n') {
            input[used]=0;
            if(!discard) {
                if(!strcmp(input,"STOP"))stop();
                else if(!strncmp(input,"START ",6))selectPrefix(input+6);
            }
            discard=false;used=0;
        } else if(used<sizeof(input)-1)input[used++]=char(c);
        else discard=true;
    }
    if(fault || (live && millis()-started>=30000))stop();
    delay(1);
}

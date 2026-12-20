#pragma once
#include "profiles.h"
#include <esp_event.h>
#include <esp_netif.h>
#include <esp_timer.h>
#include <esp_wifi.h>
#include <mutex>

// Handheld bench AP. No IP interface, DHCP service, scan, or uplink.
class WifiFixture {
    std::mutex lock;
    esp_timer_handle_t timer{};
    bool initialized=false, running=false, failed=false;
    int64_t deadline=0;

    bool stopLocked() {
        const auto rc=esp_wifi_stop();
        running=rc!=ESP_OK && rc!=ESP_ERR_WIFI_NOT_STARTED;
        failed |= running;
        return !running;
    }
    static void elapsed(void* arg) {
        auto& self=*static_cast<WifiFixture*>(arg);
        std::lock_guard<std::mutex> guard(self.lock);
        if(self.running && esp_timer_get_time()>=self.deadline)
            self.stopLocked();
    }
    bool initialize() {
        if(initialized)return true;
        const auto net=esp_netif_init();
        const auto events=esp_event_loop_create_default();
        if((net!=ESP_OK && net!=ESP_ERR_INVALID_STATE) ||
           (events!=ESP_OK && events!=ESP_ERR_INVALID_STATE))return false;
        wifi_init_config_t config=WIFI_INIT_CONFIG_DEFAULT();
        config.nvs_enable=0;
        if(esp_wifi_init(&config)!=ESP_OK)return false;
        esp_timer_create_args_t args{};
        args.callback=elapsed;args.arg=this;args.name="fixture-expiry";
        initialized=esp_timer_create(&args,&timer)==ESP_OK &&
                    esp_wifi_set_storage(WIFI_STORAGE_RAM)==ESP_OK;
        return initialized;
    }
public:
    bool start(const Profile& profile, unsigned seconds) {
        std::lock_guard<std::mutex> guard(lock);
        if(failed || running || !profile.wifiAddress || !seconds || !initialize())return false;
        wifi_config_t cfg{};
        const size_t length=strlen(profile.name);
        if(length>sizeof(cfg.ap.ssid))return false;
        memcpy(cfg.ap.ssid,profile.name,length);cfg.ap.ssid_len=length;
        cfg.ap.channel=1;cfg.ap.beacon_interval=100;cfg.ap.max_connection=1;
        cfg.ap.authmode=WIFI_AUTH_WPA2_PSK;
        memcpy(cfg.ap.password,"synthetic-only",14);
        uint8_t addr[6];memcpy(addr,profile.wifiAddress,sizeof addr);
        if(esp_wifi_set_mode(WIFI_MODE_AP)!=ESP_OK ||
           esp_wifi_set_mac(WIFI_IF_AP,addr)!=ESP_OK ||
           esp_wifi_set_config(WIFI_IF_AP,&cfg)!=ESP_OK || esp_wifi_start()!=ESP_OK){
            stopLocked();return false;
        }
        running=true;
        const int64_t duration=int64_t(seconds)*1000000;
        deadline=esp_timer_get_time()+duration;
        uint8_t actual[6]{}, channel=0;
        wifi_second_chan_t secondary;
        if(esp_wifi_get_mac(WIFI_IF_AP,actual)!=ESP_OK || memcmp(addr,actual,6) ||
           esp_wifi_get_channel(&channel,&secondary)!=ESP_OK || channel!=cfg.ap.channel ||
           esp_timer_start_once(timer,duration)!=ESP_OK){stopLocked();return false;}
        return true;
    }
    bool stop() {
        std::lock_guard<std::mutex> guard(lock);
        if(timer)esp_timer_stop(timer);
        return !running || stopLocked();
    }
    bool on() { std::lock_guard<std::mutex> guard(lock); return running; }
    bool error() { std::lock_guard<std::mutex> guard(lock); return failed; }
};

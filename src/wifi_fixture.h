#pragma once
#include "profiles.h"
#include "bench_start.h"
#include <esp_event.h>
#include <esp_netif.h>
#include <esp_timer.h>
#include <esp_wifi.h>
#include <mutex>

// Handheld bench AP. No IP interface, DHCP service, scan, or uplink. Channel 1 unless the
// USB bench names another (see bench_start.h).
//
// A start that fails says which driver call failed and with what (failedCall, failedErr).
// When the radio is confirmed off afterwards (stopped, or never started), error() stays
// false and the next start may be tried; only a stop the driver refuses is lasting.
class WifiFixture {
    std::mutex lock;
    esp_timer_handle_t timer{}, again{};      // The deadline; the next request of a device that asks.
    Asking request;
    RawFrames raw;                            // The raw frames of a from-the-air pad, when one is playing.
    bool initialized=false, running=false, failed=false;
    unsigned refused=0;                       // Requests the driver has refused in a row.
    int64_t deadline=0;
    const char* call=nullptr;
    esp_err_t err=ESP_OK;

    // Records the first failing call of a start; true when `rc` is ESP_OK.
    bool ok(const char* name, esp_err_t rc) {
        if(rc==ESP_OK)return true;
        if(!call){call=name;err=rc;}
        return false;
    }
    bool stopLocked() {
        if(again)esp_timer_stop(again);
        const auto rc=esp_wifi_stop();
        running=rc!=ESP_OK && rc!=ESP_ERR_WIFI_NOT_STARTED;
        if(running)ok("esp_wifi_stop",rc);
        failed |= running;
        return !running;
    }
    static void elapsed(void* arg) {
        auto& self=*static_cast<WifiFixture*>(arg);
        std::lock_guard<std::mutex> guard(self.lock);
        if(self.running && esp_timer_get_time()>=self.deadline)
            self.stopLocked();
    }
    // Asks once more, every tenth of a second while the run lasts.
    static void ask(void* arg) {
        auto& self=*static_cast<WifiFixture*>(arg);
        std::lock_guard<std::mutex> guard(self.lock);
        if(!self.running || esp_timer_get_time()>=self.deadline)return;
        esp_err_t rc=ESP_OK;
        if(self.raw.count)                                   // A from-the-air pad: send its one or two frames each tick.
            for(uint8_t i=0;i<self.raw.count && rc==ESP_OK;++i)rc=esp_wifi_80211_tx(WIFI_IF_STA,self.raw.bytes[i],self.raw.size[i],true);
        else rc=esp_wifi_80211_tx(WIFI_IF_STA,self.request.bytes,self.request.size,true);
        if(rc==ESP_OK){self.refused=0;return;}
        // A second of refusals: nothing is going out, so the radio is stopped and the run sees it go off
        // (a fault on the page), with the call and its error kept for the USB line.
        if(++self.refused<refusedLimit)return;
        self.ok("esp_wifi_80211_tx",rc);
        self.stopLocked();
    }
    bool initialize() {
        if(initialized)return true;
        const auto net=esp_netif_init();
        const auto events=esp_event_loop_create_default();
        if(net!=ESP_ERR_INVALID_STATE && !ok("esp_netif_init",net))return false;
        if(events!=ESP_ERR_INVALID_STATE && !ok("esp_event_loop_create_default",events))return false;
        wifi_init_config_t config=WIFI_INIT_CONFIG_DEFAULT();
        config.nvs_enable=0;
        if(!ok("esp_wifi_init",esp_wifi_init(&config)))return false;
        esp_timer_create_args_t args{};
        args.callback=elapsed;args.arg=this;args.name="fixture-expiry";
        // Country US, the owner's choice (2026-12-13), with 802.11d off so it stays US. Set here,
        // once, before the first Wi-Fi start, whether a pad or the USB bench asks for it. Kept
        // in RAM only (storage above). Bluetooth does not use it.
        esp_timer_create_args_t next{};
        next.callback=ask;next.arg=this;next.name="fixture-ask";
        initialized=ok("esp_timer_create",esp_timer_create(&args,&timer)) &&
                    ok("esp_timer_create",esp_timer_create(&next,&again)) &&
                    ok("esp_wifi_set_storage",esp_wifi_set_storage(WIFI_STORAGE_RAM)) &&
                    ok("esp_wifi_set_country_code",esp_wifi_set_country_code("US",false));
        return initialized;
    }
    // Whether the driver's own rules let an AP use `channel`, as esp_wifi_set_config will judge
    // it (read from the pinned driver, libnet80211's wifi_softap_set_config): the band mode
    // must include the channel's band, and the country must list it (US, set in initialize;
    // see bench_start.h). Checked first, so a channel the country does not allow is refused
    // without touching the radio.
    bool allowedHere(unsigned channel) {
        wifi_band_mode_t mode{};
        if(!ok("esp_wifi_get_band_mode",esp_wifi_get_band_mode(&mode)))return false;
        const bool five=fiveGhzChannel(channel);
        if(!(static_cast<unsigned>(mode) & (five?2u:1u)))return ok("band_mode",ESP_ERR_INVALID_STATE);
        wifi_country_t country{};
        if(!ok("esp_wifi_get_country",esp_wifi_get_country(&country)))return false;
        if(!five)return channel>=country.schan && channel<country.schan+country.nchan ? true : ok("country",ESP_ERR_INVALID_ARG);
        const uint32_t bit=channel<=64 ? (channel-36)/4+1 : channel<=144 ? (channel-100)/4+9 : (channel-149)/4+21;
        return (country.wifi_5g_channel_mask>>bit)&1u ? true : ok("country",ESP_ERR_INVALID_ARG);
    }
public:
    bool start(const Profile& profile, unsigned seconds, unsigned channel=1) {
        std::lock_guard<std::mutex> guard(lock);
        call=nullptr;err=ESP_OK;refused=0;
        if(failed || running)return ok("fixture",ESP_ERR_INVALID_STATE);
        raw=RawFrames{};
        if(!profile.wifiAddress || !seconds || !fixtureChannelAllowed(channel))return ok("fixture",ESP_ERR_INVALID_ARG);
        if(!initialize() || !allowedHere(channel))return false;
        wifi_config_t cfg{};
        const size_t length=strlen(profile.name);
        if(length>sizeof(cfg.ap.ssid))return ok("fixture",ESP_ERR_INVALID_ARG);
        memcpy(cfg.ap.ssid,profile.name,length);cfg.ap.ssid_len=length;
        cfg.ap.channel=static_cast<uint8_t>(channel);cfg.ap.beacon_interval=100;cfg.ap.max_connection=1;
        cfg.ap.authmode=WIFI_AUTH_WPA2_PSK;
        memcpy(cfg.ap.password,"synthetic-only",14);
        uint8_t addr[6];memcpy(addr,profile.wifiAddress,sizeof addr);
        // A device that asks, or a from-the-air pad, is a station: no network of its own, only the frames it sends.
        const bool station=profile.asks || profile.rawKind!=RawKind::None;
        const auto side=station?WIFI_IF_STA:WIFI_IF_AP;
        if(!ok("esp_wifi_set_mode",esp_wifi_set_mode(station?WIFI_MODE_STA:WIFI_MODE_AP)) ||
           !ok("esp_wifi_set_mac",esp_wifi_set_mac(side,addr)) ||
           (!station && !ok("esp_wifi_set_config",esp_wifi_set_config(WIFI_IF_AP,&cfg))) ||
           !ok("esp_wifi_start",esp_wifi_start()) ||
           (station && !ok("esp_wifi_set_channel",esp_wifi_set_channel(cfg.ap.channel,WIFI_SECOND_CHAN_NONE)))){
            stopLocked();return false;
        }
        running=true;
        const int64_t duration=int64_t(seconds)*1000000;
        deadline=esp_timer_get_time()+duration;
        uint8_t actual[6]{}, onChannel=0;
        wifi_second_chan_t secondary;
        if(!ok("esp_wifi_get_mac",esp_wifi_get_mac(side,actual)) ||
           (memcmp(addr,actual,6) && !ok("mac_check",ESP_ERR_INVALID_MAC)) ||
           !ok("esp_wifi_get_channel",esp_wifi_get_channel(&onChannel,&secondary)) ||
           (onChannel!=cfg.ap.channel && !ok("channel_check",ESP_ERR_INVALID_STATE)) ||
           !ok("esp_timer_start_once",esp_timer_start_once(timer,duration))){stopLocked();return false;}
        if(profile.asks || profile.rawKind!=RawKind::None) {
            esp_err_t first=ESP_OK;
            if(profile.rawKind!=RawKind::None) {
                raw=air_raw(profile);
                for(uint8_t i=0;i<raw.count && first==ESP_OK;++i)first=esp_wifi_80211_tx(WIFI_IF_STA,raw.bytes[i],raw.size[i],true);
            } else {
                request=asking(profile);
                first=esp_wifi_80211_tx(WIFI_IF_STA,request.bytes,request.size,true);
            }
            if(!ok("esp_wifi_80211_tx",first) ||
               !ok("esp_timer_start_periodic",esp_timer_start_periodic(again,100000))) {
                esp_timer_stop(timer);stopLocked();return false;
            }
        }
        return true;
    }
    bool stop() {
        std::lock_guard<std::mutex> guard(lock);
        if(timer)esp_timer_stop(timer);
        return !running || stopLocked();
    }
    bool on() { std::lock_guard<std::mutex> guard(lock); return running; }
    static constexpr unsigned refusedLimit=10;
    bool error() { std::lock_guard<std::mutex> guard(lock); return failed; }
    // The call that made the last start fail, and its error; null when it did not fail.
    const char* failedCall() { std::lock_guard<std::mutex> guard(lock); return call; }
    esp_err_t failedErr() { std::lock_guard<std::mutex> guard(lock); return err; }
};
